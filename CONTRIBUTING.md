# Contributing to fritillaria

## Project settings

| Setting | Source of truth |
| --- | --- |
| Purpose and deliverable | A Python library and the `fritillaria` command: Excel and Word forms as searchable text |
| Target environments | Linux and macOS with LibreOffice 7.2 or later. Windows has not been tried |
| Python | Development version in `.python-version`; supported minimum in `pyproject.toml` |
| Tools | mise pins uv and Betterleaks in `mise.toml`. LibreOffice is installed by hand and is not pinned |
| Dependencies | Runtime range in `pyproject.toml`. Developer tools use the `dev` group |
| Reproducibility | `uv.lock` pins the development and CI environment |
| Quality | Ruff formatting and lint, mypy, pytest, package build, Betterleaks; the Git hooks run the same tools on each commit |
| Documentation | A README for users, and measurements in `docs/`. In English |
| Distribution | Source repository only. No package publishing job is configured |
| License | Apache-2.0; LICENSE and NOTICE are included in the wheel and the sdist |

The package version is defined by `project.version`; the exported `__version__` must agree.

## Setup and validation

Install LibreOffice and [mise](https://mise.jdx.dev/getting-started.html), inspect the checkout configuration, then run:

```bash
mise trust
mise install
mise run setup
mise run check
```

`setup` installs the locked dependencies and the Git hooks. `check` runs formatting, lint, mypy, the tests, the package build with a check that the sdist holds what the tests read, and the secret scan with `uv run --frozen --no-sync`, so it never resolves or updates dependencies. For an intentional dependency change, edit `pyproject.toml`, run `mise exec -- uv lock`, review the diff, then run setup and check. `mise run format` applies formatting.

Tests that need LibreOffice are skipped where it is missing, so look at the number of skipped tests before relying on a local run. CI fails when LibreOffice is missing. Actions are pinned to commit SHAs; update the SHA and the version comment together.

## Code

- Keep a module to about a hundred lines and a function to about thirty. Split by what each part is responsible for, not by the count.
- Put blank lines between input validation, computation and state changes, and around `if` and `for` blocks.
- Explain responsibilities, inputs, outputs, failure conditions and constraints in docstrings. Use comments for reasons, not for restating the code.
- Add type hints everywhere. Do not suppress a check globally to hide a failure.
- Content that a person cannot see must not come out without a notice. A change to what is left out needs a test and a line in the README.

## Tests

- Fixes need a test that fails before the fix.
- Tests build their own small files. Do not add documents from other people.
- The example in the README that shows its output is run by the tests.
- No check downloads a model or a dataset.

## Commits

- One meaningful change per commit, with the code, tests and documentation it needs.
- Subjects start with a type prefix such as `feat:`, `fix:`, `docs:`, `test:` or `chore:`, followed by a lowercase summary in English.

## Public content and secret scanning

Public documents are written in English. Public files must be sufficient without local notes and must not contain personal paths, private links, tokens or keys. Japanese text in tests is input for the code under test, and stays as it is.

`mise run secrets` runs the pinned Betterleaks over the tracked files and all locally available Git refs. Provider validation is disabled; findings and scanner errors fail the task. Redacted reports stay in the ignored `build/security/`. Pattern detection does not guarantee that no secret exists.
