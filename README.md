# context-budget

Pack a repo into one markdown bundle under a token budget, ready to paste
into an AI agent's context. Dependency-free Python, one command.

```sh
pipx install context-budget    # or: pip install context-budget
context-budget . --budget 32000 > bundle.md
```

## What it does

- Walks the repo respecting `.gitignore` and `.contextignore`
  (gitignore-lite: globs, directory patterns, `**`, negation, anchored paths)
- Skips binaries, lockfiles, `node_modules`, `.git`, build output and
  files over 512 KB
- Estimates tokens per file (about 4 characters per token; an estimate
  for budgeting, not a real tokenizer, so leave headroom)
- Ranks files: README first, then manifests (`pyproject.toml`,
  `package.json`, `Cargo.toml`, ...), then entry points and root files,
  then docs, then everything else, recent and small winning ties
- Selects files until the budget is spent and reports what was dropped
  and why, instead of silently truncating

## Usage

```sh
context-budget .                        # 32k token bundle to stdout
context-budget . --budget 8000          # tighter budget
context-budget . --json                 # manifest: per-file tokens + dropped
context-budget . -o bundle.md           # write to a file, summary on stderr
```

To narrow the bundle without editing ignore files, quote globs so the shell
passes them through:

```sh
context-budget . --include 'src/**/*.py' --include 'README.md' --exclude 'src/generated/'
```

Repeat `--include` to select files matching any of the patterns. With no
includes, all eligible files are considered. `--exclude` is also repeatable
and takes precedence. Both use `.contextignore` glob syntax, but take
positive patterns only: blank values, comments (`#`) and negations (`!`)
are errors. The usual ignores and built-in skips still apply, and filtering
happens before ranking and budgeting.

Example manifest entry:

```json
{"path": "src/main.py", "tokens": 412, "bytes": 1648}
```

Dropped entries carry a reason: `lockfile`, `binary file`,
`ignored by .gitignore/.contextignore`, `skipped directory`,
`not matched by --include`, `excluded by --exclude`, or
`over budget (N tokens, M left)`.

Add a `.contextignore` for files git tracks but an agent does not need:
generated docs, fixtures, snapshots, vendored code.

## GitHub Action

Generate a context bundle in CI, for example to attach to an issue or feed
a review agent:

```yaml
- uses: gsing120/context-budget@v1
  with:
    path: .
    budget: 32000
    output: bundle.md
```

## Honest limits

Token counts are estimates. Ignore matching is gitignore-lite, not full
git: nested `.gitignore` files below the root are not read. Ranking is a
heuristic; check the manifest if a file you expected is missing, the
dropped list will say why.

## Licence

MIT

## Sibling tools

- [skill-scan](https://github.com/gsing120/skill-scan): safety scanner for agent skills
- [agentmd-lint](https://github.com/gsing120/agentmd-lint): lint AGENTS.md and CLAUDE.md
- [context-budget](https://github.com/gsing120/context-budget): pack a repo into an agent context under a token budget
- [env-doctor](https://github.com/gsing120/env-doctor): check .env against .env.example, values never printed
