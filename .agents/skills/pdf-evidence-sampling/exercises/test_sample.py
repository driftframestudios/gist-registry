from io import BytesIO
import json
import unittest

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link

from sample import sample


class SampleTests(unittest.TestCase):
    def setUp(self):
        writer = PdfWriter()
        for _ in range(2):
            writer.add_blank_page(width=200, height=100)
        writer.add_metadata({"/Author": "Fixture author"})
        writer.add_annotation(1, Link(rect=(10, 10, 80, 30), url="https://example.org/private-value"))
        stream = BytesIO()
        writer.write(stream)
        self.reader = PdfReader(stream)

    def test_reports_only_selected_pages_and_action_kinds(self):
        result = sample(self.reader, [2, 1], "Fixture author")
        self.assertEqual(result, {"pages": 2, "infoAuthorMatches": True, "observedPages": [
            {"page": 2, "linkActions": {"URI": 1}}, {"page": 1, "linkActions": {}}]})
        self.assertNotIn("private-value", json.dumps(result))
        self.assertNotIn("Fixture author", json.dumps(result))

    def test_compares_independent_expectation(self):
        self.assertFalse(sample(self.reader, [1], "Another author")["infoAuthorMatches"])

    def test_rejects_invalid_selections(self):
        for pages in ([], [0], [3], [1, 1], list(range(1, 10))):
            with self.subTest(pages=pages), self.assertRaises(ValueError):
                sample(self.reader, pages, "Fixture author")
