# Contributing to ookcite-ssg

Thank you for contributing to **ookcite-ssg** (part of **TurtleTech ehf**).
All repositories follow the canonical [TurtleTech Developer Standards](https://github.com/TurtleTech-ehf/ttech-dev-standards).

## Branches and commits

1. Branch from `develop` using a descriptive topic branch (`feat/<slug>`, `fix/<slug>`, `docs/<slug>`, `security/<slug>`).
2. Write every commit message using **Conventional Commits** (`feat:`, `fix:`, `security:`, `perf:`, `refactor:`, `docs:`, `test:`, `build:`, `ci:`, `chore:`, `style:`).
3. Verify your commits locally before opening a pull request:

```bash
cog check --from-latest-tag --ignore-merge-commits
```

4. Releases merge `develop -> main` (`--no-ff`) and cut annotated SemVer tags (`vX.Y.Z`) via `cog bump --auto`.
   This runs `scripts/set-version.sh`, which writes the version into every package; a test fails when one of them differs.
   When you push a tag `vX.Y.Z` on `main`, the Release workflow publishes the GitHub release and Zenodo archives it.
   Push the tag only after the checks on `main` pass.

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
(cd packages/core && npm ci && npm run build && npm test)
(cd packages/js-ssg && npm test)
for file in packages/jekyll-ookcite/test/*.rb; do ruby "$file"; done
for file in packages/wordpress-ookcite/tests/*.php; do php "$file"; done
(cd packages/quarto-ookcite && lua5.4 test/test_lua.lua && pandoc lua test/test_shared.lua && pandoc lua test/test_formats.lua)
```

Edit the browser script in `packages/core/ts/ookcite-ssg.ts`.
Build it with Node 24 and the locked compiler in `packages/core`.
The build writes `src/ookcite-ssg.js`.
Run `python3 scripts/sync_assets.py` to copy that script, the stylesheet and the Python parser to the plugins.
Commit the copies with the source. The tests compare them byte for byte.

The browser script and the parsers use the same records in `tests/shared`. Add each new record shape there.
The reading examples cover a public manuscript, a download and a private invitation.
Check the visible links as well as the data in the page.

## Before review

Read the entire diff, including the copies that a site will serve.

- Remove temporary code and simplify the parts that are hard to explain.
- Choose names that explain what each value represents.
- Document schema changes, migration steps and how to roll back.
- Check input bounds, error messages and the outcome of a failed request.
- Test the result a reader gets. Run the formatters, linters and test suites.

## Security

Never commit secrets, credentials, or live tokens. See `SECURITY.md` for coordinated vulnerability reporting.
