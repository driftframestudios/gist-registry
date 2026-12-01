# Inspect a PDF locally

Supply a trusted PDF, its expected author, and one to eight one-based page numbers. The [skill contract](SKILL.md) helps choose the pages. The [tool guide](references/tool-selection.md) helps choose between structural evidence, a crop and a reader journey.

## Concrete example

From this skill directory, use an isolated Python environment with pypdf. The exercise reads the file locally, compares its PDF Info author and reports counts of link actions. Exit code 1 flags a different author. Exit code 2 identifies an input or page-selection problem.

```sh
uv run --isolated --with 'pypdf>=6,<8' python exercises/sample.py deck.pdf --author 'Expected Author' --pages 1 5 9
uv run --isolated --with 'pypdf>=6,<8' python -m unittest discover -s exercises
```

A report can contain the right number of links and still send the reader to the wrong destination. Use an independently expected target to answer that question. The output omits metadata values, page text and target URLs. The parser may emit diagnostics on malformed files, so keep execution and diagnostics local. The page limit bounds the returned observations. Parser memory and input complexity require separate resource limits for unfamiliar files.
