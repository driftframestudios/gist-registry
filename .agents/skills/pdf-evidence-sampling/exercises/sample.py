"""Inspect selected pages of a trusted PDF without transmitting its contents."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import json
from pathlib import Path
from types import MappingProxyType
from typing import Final, TypedDict

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError
from pypdf.generic import (
    ArrayObject, ByteStringObject, DictionaryObject, NameObject, NullObject,
    PdfObject, TextStringObject,
)


class PageObservation(TypedDict):
    page: int
    linkActions: dict[str, int]


class SampleReport(TypedDict):
    pages: int
    infoAuthorMatches: bool
    observedPages: list[PageObservation]


class RequestError(ValueError):
    """The caller can correct the selection or expected author."""


class DocumentError(ValueError):
    """The caller needs a readable document with supported PDF objects."""


_ACTIONS: Final[Mapping[str, str]] = MappingProxyType({
    "/URI": "URI", "/GoTo": "GoTo", "/GoToR": "GoToR", "/Launch": "Launch",
})


def _selection(pages: Sequence[int], author: str) -> tuple[int, ...]:
    """Capture one-based page numbers in the requested order.

    >>> _selection([3, 1], "Reviewer")
    (3, 1)
    >>> _selection([True], "Reviewer")
    Traceback (most recent call last):
    ...
    sample.RequestError: Use positive integer page numbers.
    """
    if not isinstance(author, str) or not author or author.isspace():
        raise RequestError("Supply the expected author.")
    if (not isinstance(pages, Sequence) or isinstance(pages, (str, bytes, bytearray, memoryview))
            or not 1 <= len(pages) <= 8):
        raise RequestError("Select one to eight distinct pages.")
    selected = tuple(pages)
    if any(type(number) is not int or number < 1 for number in selected):
        raise RequestError("Use positive integer page numbers.")
    if len(set(selected)) != len(selected):
        raise RequestError("Select each page once.")
    return selected


def _field(record: DictionaryObject, key: str) -> PdfObject | None:
    """Resolve indirect fields and treat PDF null dictionary entries as absent."""
    if key not in record:
        return None
    value = record[key]  # pypdf resolves indirect references on indexed access.
    if value is None:
        raise DocumentError(f"Could not resolve the {key} field.")
    return None if isinstance(value, NullObject) else value


def _link_kind(annotation: DictionaryObject) -> str | None:
    """Classify the primary declaration without following its target or action chain.

    >>> link = DictionaryObject({NameObject("/Subtype"): NameObject("/Link")})
    >>> _link_kind(link)
    'unspecified'
    >>> link[NameObject("/A")] = DictionaryObject({NameObject("/S"): NameObject("/URI")})
    >>> _link_kind(link)
    'URI'
    """
    subtype = _field(annotation, "/Subtype")
    if not isinstance(subtype, NameObject):
        raise DocumentError("Expected an annotation subtype name.")
    if subtype != "/Link":
        return None
    destination = _field(annotation, "/Dest")
    action = _field(annotation, "/A")
    if destination is not None:
        if action is not None:
            raise DocumentError("A link declares both a destination and an action.")
        if not isinstance(destination, (NameObject, TextStringObject, ByteStringObject, ArrayObject)):
            raise DocumentError("Expected a named or explicit link destination.")
        return "destination"
    if action is None:
        return "unspecified"
    if not isinstance(action, DictionaryObject):
        raise DocumentError("Expected a link action dictionary.")
    name = _field(action, "/S")
    if not isinstance(name, NameObject):
        raise DocumentError("Expected a link action name.")
    return _ACTIONS.get(name, "other")


def _link_counts(page: DictionaryObject) -> dict[str, int]:
    annotations = _field(page, "/Annots")
    if annotations is None:
        return {}
    if not isinstance(annotations, ArrayObject):
        raise DocumentError("Expected an annotation array.")
    counts: Counter[str] = Counter()
    for entry in annotations:
        annotation = entry.get_object()
        if not isinstance(annotation, DictionaryObject):
            raise DocumentError("Expected an annotation dictionary.")
        kind = _link_kind(annotation)
        if kind is not None:
            counts[kind] += 1
    return dict(counts)


def _author_matches(reader: PdfReader, expected: str) -> bool:
    info = _field(reader.trailer, "/Info")
    if info is None:
        return False
    if not isinstance(info, DictionaryObject):
        raise DocumentError("Expected a document information dictionary.")
    author = _field(info, "/Author")
    if author is None:
        return False
    if not isinstance(author, TextStringObject):
        raise DocumentError("Expected decodable PDF Info author text.")
    return author == expected


def sample(reader: PdfReader, pages: Sequence[int], author: str) -> SampleReport:
    """Return the Info-author comparison and ordered primary-link histograms."""
    selected = _selection(pages, author)
    if reader.is_encrypted:
        raise DocumentError("Select an authorized, unencrypted copy.")
    try:
        page_tree = reader.pages
        total = len(page_tree)
        if max(selected) > total:
            raise RequestError("A selected page is outside the document.")
        observations: list[PageObservation] = []
        for number in selected:
            try:
                counts = _link_counts(page_tree[number - 1])
            except DocumentError as error:
                raise DocumentError(f"Page {number}: {error}") from error
            observations.append({"page": number, "linkActions": counts})
        return {"pages": total, "infoAuthorMatches": _author_matches(reader, author),
                "observedPages": observations}
    except PyPdfError as error:
        raise DocumentError("Could not read the selected PDF objects.") from error


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--author", required=True)
    parser.add_argument("--pages", nargs="+", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        with args.pdf.open("rb") as stream:
            result = sample(PdfReader(stream), args.pages, args.author)
    except (RequestError, DocumentError) as error:
        parser.exit(2, f"{error}\n")
    except OSError:
        parser.exit(2, "Check access to the local PDF and retry.\n")
    except DependencyError:
        parser.exit(2, "Select an authorized, unencrypted PDF or check the parser installation.\n")
    except PyPdfError:
        parser.exit(2, "Could not open the PDF. Check the source file.\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["infoAuthorMatches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
