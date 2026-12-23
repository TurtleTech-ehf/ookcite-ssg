# Contributing to ookcite-ssg

Thank you for contributing to **ookcite-ssg** (part of **TurtleTech ehf**).
All repositories follow the canonical [TurtleTech Developer Standards](https://github.com/TurtleTech-ehf/ttech-dev-standards).

## Branching & Commit Conventions

1. Branch from `develop` using a descriptive topic branch (`feat/<slug>`, `fix/<slug>`, `docs/<slug>`, `security/<slug>`).
2. Write every commit message using **Conventional Commits** (`feat:`, `fix:`, `security:`, `perf:`, `refactor:`, `docs:`, `test:`, `build:`, `ci:`, `chore:`, `style:`).
3. Verify your commits locally before opening a pull request:

```bash
cog check --from-latest-tag --ignore-merge-commits
```

4. Releases merge `develop -> main` (`--no-ff`) and cut annotated SemVer tags (`vX.Y.Z`) via `cog bump --auto`.
   This runs `scripts/set-version.sh`, which writes the version into every package; a test fails when one of them differs.

## Tests

`tests/` builds a site with every generator from the same records and compares the pages. It needs Hugo, Jekyll, pandoc, Emacs, TeX Live and:

```bash
pip install pytest mkdocs shibuya -e packages/sphinx-ookcite -e packages/mkdocs-ookcite
python3 -m pytest tests
```

Each package has tests of its own:

```bash
(cd packages/sphinx-ookcite && python3 -m pytest)
(cd packages/mkdocs-ookcite && python3 -m pytest)
(cd packages/core && npm install --no-package-lock && npm test)
(cd packages/js-ssg && npm test)
for file in packages/jekyll-ookcite/test/*.rb; do ruby "$file"; done
for file in packages/wordpress-ookcite/tests/*.php; do php "$file"; done
(cd packages/quarto-ookcite && lua5.4 test/test_lua.lua && pandoc lua test/test_shared.lua && pandoc lua test/test_formats.lua)
```

`packages/core` holds the browser script, the stylesheet and `python/records.py`. Edit them there and run `python3 scripts/sync_assets.py`; a test fails when a copy differs. A new record shape goes into `tests/shared`, so that every plugin has to read it.

## Pull Request Checklist

Before requesting review, self-review your full `git diff` against our five technical review axes:
- **Complexity:** Is accidental scaffolding removed?
- **Comprehensibility:** Can another engineer understand the code directly without guesswork?
- **Risk & Reversibility:** Are migrations, schema changes, and rollback steps documented?
- **Robustness:** Are bounds, errors, and failure modes handled cleanly?
- **Verifiability:** Do tests verify real invariants (not tautological assertions), and did formatters/linters/tests pass?

## Security

Never commit secrets, credentials, or live tokens. See `SECURITY.md` for coordinated vulnerability reporting.
