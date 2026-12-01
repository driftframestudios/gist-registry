"""Inspect selected pages of a trusted PDF without transmitting its contents."""

import argparse
from collections import Counter
import json
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def sample(reader, pages, author):
    if reader.is_encrypted:
        raise ValueError("Select an authorized, readable copy.")
    total = len(reader.pages)
    if not 1 <= len(pages) <= 8 or len(set(pages)) != len(pages):
        raise ValueError("Select one to eight distinct pages.")
    if any(page < 1 or page > total for page in pages):
        raise ValueError("A selected page is outside the document.")
    if not author.strip():
        raise ValueError("Supply the expected author.")

    observations = []
    for number in pages:
        counts = Counter()
        page = reader.pages[number - 1]
        annotations = page["/Annots"] if "/Annots" in page else ()
        for ref in annotations:
            annotation = ref.get_object()
            if annotation.get("/Subtype") != "/Link":
                continue
            if "/Dest" in annotation:
                kind = "destination"
            elif "/A" in annotation:
                action = annotation["/A"].get("/S")
                kind = action[1:] if action in ("/URI", "/GoTo", "/GoToR", "/Launch") else "other"
            else:
                kind = "unspecified"
            counts[kind] += 1
        observations.append({"page": number, "linkActions": dict(counts)})
    metadata = reader.metadata
    return {"pages": total, "infoAuthorMatches": metadata is not None and metadata.author == author,
            "observedPages": observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--author", required=True)
    parser.add_argument("--pages", nargs="+", type=int, required=True)
    args = parser.parse_args()
    try:
        with args.pdf.open("rb") as stream:
            result = sample(PdfReader(stream), args.pages, args.author)
    except (OSError, PdfReadError, ValueError) as error:
        parser.exit(2, f"Could not inspect the selected PDF: {error}\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["infoAuthorMatches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
