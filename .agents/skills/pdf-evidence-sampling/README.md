# Inspect a PDF locally

Supply a trusted PDF, its expected author, and one to eight one-based page numbers. The [skill contract](SKILL.md) helps choose the pages. The [tool guide](references/tool-selection.md) helps choose between structural evidence, a crop and a reader journey.

## Concrete example

From this skill directory, use an isolated Python environment with pypdf. The exercise reads the file locally, compares its PDF Info author and reports counts of link actions. Exit code 1 flags a different author. Exit code 2 asks the caller to correct the request, restore file access, or supply a readable document. Library callers can catch `RequestError` for page or author inputs and `DocumentError` for document structure.

```sh
uv run --isolated --with 'pypdf>=6,<8' python exercises/sample.py deck.pdf --author 'Expected Author' --pages 1 5 9
uv run --isolated --with 'pypdf>=6,<8' python -m unittest discover -s exercises
```

The test command also executes the short examples in the Python docstrings. Link counts describe primary declarations. A named or explicit destination contributes to `destination`. A link with no primary declaration contributes to `unspecified`. An unfamiliar action name contributes to `other`. A malformed or conflicting declaration ends the sample and identifies the affected page. The sampler resolves indirect PDF fields and compares decoded Info author text exactly, including spaces. Missing author metadata produces a mismatch.

The sampler visits each annotation on each selected page once and stores one histogram per selected page. The page selection is capped at eight and the histogram vocabulary is fixed. These bounds describe the sampler's working collections. pypdf also opens the cross-reference table, indexes the page tree and resolves objects on demand. A small returned report can still require substantial parser memory.

A report can contain the right number of links and still send the reader to the wrong destination. Use an independently expected target to answer that question. The output omits metadata values, page text and target URLs. The parser may emit diagnostics on malformed files, so keep execution and diagnostics local. The page limit bounds the returned observations. Parser memory and input complexity require separate resource limits for unfamiliar files.
