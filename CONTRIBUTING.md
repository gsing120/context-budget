# Contributing

Small, dependency-free, and honest about its estimates. Contributions that
keep it that way are welcome.

Good first contributions:

- A ranking signal: a manifest or entry-point name we miss, with a fixture
  showing it ranked correctly.
- An ignore-matching case: a `.gitignore` pattern we handle wrong, as a
  failing test in `tests/test_packer.py` plus the fix.
- A skip rule: a generated-file type that should never be packed, with the
  reason string it should report.
- A tokenizer option behind a flag, as long as the default stays
  dependency-free and the estimate stays labelled an estimate.

Run the tests before opening a PR:

```sh
python -m pytest tests -q
python -m context_budget . --budget 8000 --json
```

One change per PR. If you change ranking, say in the PR which files moved
and why that is better for an agent reading the bundle.
