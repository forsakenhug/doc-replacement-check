# Doc Replacement Check

Read-only, zero-dependency guard for an automatic whole-document replacement
plan. A placeholder HTML comment must never replace a real document merely
because the analysis marked it auto-fixable. Run before an existing writer,
not instead of review:

```sh
python doc_replacement_check.py plan.json
python -m unittest -v
```

The plan is a JSON array of entries, for example:

```json
[
  {
    "auto_fixable": true,
    "current_content": "# Project\nRun the tests.",
    "proposed_content": "<!-- Add missing documentation -->"
  }
]
```

The CLI exits 1 and reports a blocked entry index (zero-based) when an automatic
replacement contains only whitespace and complete HTML comments. Entries
marked `auto_fixable: false` are ignored; malformed fields or JSON exit 2.
Exit 0 means this narrow check passed, not that the replacement is correct.
Paths in the input are ignored, no files are changed, and the report omits
document text. The runner does not perform the replacement, check that the
live source still matches the snapshot, approve a fix, or certify semantic
correctness. A deliberately comment-only document must be reviewed manually.

The tests use a fabricated 60-line document, empty and multi-comment content,
manual-review flags, actual replacement text, code examples, malformed entries,
and the real CLI with input/source byte preservation.

Motivated by [staksmith #106](https://github.com/hackastak/staksmith/issues/106).
The upstream shell workflow was inspected, not executed or patched.
