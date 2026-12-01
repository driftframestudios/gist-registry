from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import doctest
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
import unittest

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.errors import PyPdfError
from pypdf.generic import (
    ArrayObject, DictionaryObject, NameObject, NullObject, PdfObject, TextStringObject,
)

import sample as sampling
from sample import DocumentError, RequestError, main, sample


def fixture() -> PdfWriter:
    writer = PdfWriter()
    for _ in range(2):
        writer.add_blank_page(width=200, height=100)
    writer.add_metadata({"/Author": "Fixture author"})
    writer.add_annotation(1, Link(rect=(10, 10, 80, 30), url="https://example.org/private-value"))
    return writer


def reopen(writer: PdfWriter) -> PdfReader:
    stream = BytesIO()
    writer.write(stream)
    return PdfReader(stream)


def link(**fields: PdfObject) -> DictionaryObject:
    obj = DictionaryObject({NameObject("/Subtype"): NameObject("/Link")})
    for key, value in fields.items():
        obj[NameObject(f"/{key}")] = value
    return obj


def action(kind: PdfObject) -> DictionaryObject:
    return DictionaryObject({NameObject("/S"): kind})


class SampleTests(unittest.TestCase):
    def test_reports_only_selected_pages_and_action_kinds(self) -> None:
        result = sample(reopen(fixture()), [2, 1], "Fixture author")
        self.assertEqual(result, {"pages": 2, "infoAuthorMatches": True, "observedPages": [
            {"page": 2, "linkActions": {"URI": 1}}, {"page": 1, "linkActions": {}}]})
        self.assertNotIn("private-value", json.dumps(result))
        self.assertNotIn("Fixture author", json.dumps(result))

    def test_counts_declared_actions_across_indirect_objects(self) -> None:
        writer = fixture()
        # Allocate indirect primitive objects to exercise actual serialized references.
        kind = writer._add_object(NameObject("/URI"))
        indirect = writer._add_object(action(kind))
        annotations = ArrayObject([
            link(A=indirect), link(A=action(NameObject("/URI")), Dest=NullObject()),
            link(A=action(NameObject("/GoTo"))), link(A=action(NameObject("/GoToR"))),
            link(A=action(NameObject("/Launch"))), link(A=action(NameObject("/CustomFixture"))),
            link(Dest=NameObject("/expected")), link(A=NullObject()),
            DictionaryObject({NameObject("/Subtype"): NameObject("/Text")}),
        ])
        writer.pages[0][NameObject("/Annots")] = writer._add_object(annotations)
        report = sample(reopen(writer), [1], "Fixture author")
        self.assertEqual(report["observedPages"], [{"page": 1, "linkActions": {
            "URI": 2, "GoTo": 1, "GoToR": 1, "Launch": 1, "other": 1,
            "destination": 1, "unspecified": 1}}])

    def test_annotation_structure_is_distinct_from_an_empty_inventory(self) -> None:
        for value in (DictionaryObject(), ArrayObject([NullObject()]),
                      ArrayObject([link(A=TextStringObject("private-value"))]),
                      ArrayObject([link(A=action(TextStringObject("/URI")))]),
                      ArrayObject([link(Dest=NameObject("/here"), A=action(NameObject("/GoTo")))])):
            with self.subTest(value=type(value).__name__):
                writer = fixture()
                writer.pages[0][NameObject("/Annots")] = value
                reader = reopen(writer)
                self.assertEqual(sample(reader, [2], "Fixture author")["observedPages"][0]
                                 ["linkActions"], {"URI": 1})
                with self.assertRaisesRegex(DocumentError, "^Page 1:") as caught:
                    sample(reader, [2, 1], "Fixture author")
                self.assertNotIn("private-value", str(caught.exception))

    def test_author_reference_is_resolved_and_compared_exactly(self) -> None:
        writer = fixture()
        # Set the test object's reference in the writer-owned Info dictionary.
        metadata = writer._info
        assert metadata is not None
        metadata[NameObject("/Author")] = writer._add_object(TextStringObject(" A "))
        reader = reopen(writer)
        self.assertTrue(sample(reader, [1], " A ")["infoAuthorMatches"])
        self.assertFalse(sample(reader, [1], "A")["infoAuthorMatches"])

    def test_request_boundaries(self) -> None:
        reader = reopen(fixture())
        invalid_selections: tuple[object, ...] = (
            [], [0], [3], [1, 1], list(range(1, 10)), [True], [1.0], [[]], "1", b"\x01",
        )
        for invalid in invalid_selections:
            with self.subTest(selection=invalid), self.assertRaises(RequestError):
                sample(reader, cast(list[int], invalid), "Fixture author")
        with self.assertRaises(RequestError):
            sample(reader, [1], "  ")

    def test_maximum_selection_and_missing_author(self) -> None:
        writer = PdfWriter()
        for _ in range(8):
            writer.add_blank_page(width=200, height=100)
        writer.pages[0][NameObject("/Annots")] = NullObject()
        selected = list(range(8, 0, -1))
        result = sample(reopen(writer), selected, "Fixture author")
        self.assertFalse(result["infoAuthorMatches"])
        self.assertEqual(result["observedPages"], [
            {"page": number, "linkActions": {}} for number in selected
        ])

    def test_encrypted_document_requires_authorized_copy(self) -> None:
        writer = fixture()
        writer.encrypt("fixture")
        with self.assertRaisesRegex(DocumentError, "unencrypted"):
            sample(reopen(writer), [1], "Fixture author")

    def test_page_tree_failure_retains_the_parser_cause(self) -> None:
        writer = fixture()
        del writer.root_object["/Pages"]
        with self.assertRaises(DocumentError) as caught:
            sample(reopen(writer), [1], "Fixture author")
        self.assertIsInstance(caught.exception.__cause__, PyPdfError)

    def test_cli_match_and_mismatch(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "fixture.pdf")
            with path.open("wb") as output:
                fixture().write(output)
            for author, status in (("Fixture author", 0), ("Different", 1)):
                stdout = StringIO()
                with self.subTest(author=author), redirect_stdout(stdout):
                    self.assertEqual(main([str(path), "--author", author, "--pages", "2"]), status)
                    self.assertIs(json.loads(stdout.getvalue())["infoAuthorMatches"], status == 0)

    def test_cli_returns_no_partial_report_for_a_later_invalid_page(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "fixture.pdf")
            writer = fixture()
            writer.pages[1][NameObject("/Annots")] = ArrayObject([link(A=TextStringObject("private-value"))])
            with path.open("wb") as output:
                writer.write(output)
            stdout, stderr = StringIO(), StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as invalid:
                main([str(path), "--author", "Fixture author", "--pages", "1", "2"])
            self.assertEqual(invalid.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("Page 2", stderr.getvalue())
            self.assertNotIn("private-value", stderr.getvalue())

    def test_cli_access_error_omits_the_path(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "absent.pdf")
            stdout, stderr = StringIO(), StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as caught:
                main([str(path), "--author", "Test", "--pages", "1"])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("Check access", stderr.getvalue())
            self.assertNotIn(tmp, stderr.getvalue())


def load_tests(loader: unittest.TestLoader, tests: unittest.TestSuite,
               pattern: str | None) -> unittest.TestSuite:
    tests.addTests(doctest.DocTestSuite(sampling))
    return tests
