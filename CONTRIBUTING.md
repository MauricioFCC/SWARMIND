# Contributing to Swarmind

Thanks for helping improve Swarmind. This project is a Python harness for
coordinating AI coding agents with evidence-driven validation; contributions
should keep the repo reproducible and the gates green.

## Quick checklist

1. Read [`AGENTS.md`](AGENTS.md) and [`docs/README.md`](docs/README.md).
2. Create a feature branch from the default branch (`main`) or your work branch.
3. Keep changes focused; add or update tests for the behavior you touch.
4. Run the local checks before opening a Pull Request:
   ```bash
   python scripts/install.py --dry-run
   python -m pytest harness/tests/test_<module>.py -q
   python -m ruff check <changed files>
   python scripts/xtask.py check --skip tests
   python scripts/check_docs_links.py
   python scripts/check_docs_consistency.py
   ```
5. Update [`CHANGELOG.md`](CHANGELOG.md) and, when appropriate,
   [`docs/.MEJORAS_SWARMIND.md`](docs/.MEJORAS_SWARMIND.md) and the roadmap.
6. Commit with Conventional Commits in Spanish and run `python scripts/publish.py`
   when you need to push and propagate `.opencode/` to the global config.

## Development environment

- **Python 3.12+** (tested on 3.14); `uv` is the recommended installer.
- **OS:** Windows, Linux and macOS are supported; some integration tests are
  conditional on native RuscaDB binaries or POSIX features.
- **Memory:** the runtime uses **RuscaDB** local-first; do not add a second
  persistent backend without an explicit design decision.
- **Docs:** Spanish is the primary language; English summaries live under
  `docs/src/en/`. Agent and skill indexes are generated, never hand-edited.

## Coding standards

- **Tests first:** add a failing test for the behavior, then the minimal fix.
- **Docstrings:** Spanish docstrings with `Args`, `Returns` and `Raises` for
  public modules, classes and functions.
- **Errors:** readable messages with WHAT + WHY + WHERE; no silent `except`.
- **Architecture:** hexagonal + dependency injection; keep modules small and
  type hints on public APIs.
- **Coverage:** core >= 80%; prefer property-based and adversarial tests.
- **Style:** `ruff` (including preview rules where gated), `vulture` and
  architecture ratchets must pass.
- **Security:** never commit secrets; use `.env` (gitignored) or environment
  variables. `python scripts/security_scan.py` scans the repo.

## Documentation changes

- Navigation starts at [`docs/README.md`](docs/README.md); the Spanish landing
  page is [`docs/src/es/README.md`](docs/src/es/README.md).
- Keep the four Diátaxis quadrants (tutorial, how-to, reference, explanation)
  clear; put a new guide in the right section and link it from the hub.
- Regenerate indexes with `python scripts/gen_docs_index.py --write`; check
  links with `python scripts/check_docs_links.py` and counts with
  `python scripts/check_docs_consistency.py`.
- Do not document unverified claims or stale counts; measured numbers belong in
  the relevant test or gate.

## Commit Convention

Use conventional commits in Spanish:

```
<type>(<scope>): <subject>

<body>
```

Types: `feat`, `fix`, `refactor`, `perf`, `docs`, `test`, `ci`, `chore`, `security`.

Examples:

- `feat(orchestrator): add adaptive pool resizing`
- `fix(guardian): handle timeout in agent response`
- `docs(readme): ordenar mapa de documentacion y conteos reales`

## Pull Request Process

1. Create a feature branch from the default branch.
2. Make your changes following the coding and docs standards above.
3. Add or update tests and docs as needed.
4. Ensure local checks pass and include evidence in the PR description
   (commands, exit codes, pass counts).
5. Update the CHANGELOG.
6. Add at least one reviewer; resolve all discussions before merge.

## Issue Reporting

- **Bug reports:** include steps to reproduce, logs, OS/Python version and the
  command you ran.
- **Feature requests:** describe the problem, the proposed outcome and
  alternatives.
- **Configuration changes:** mention CI, linter or tooling impact.

## Security

Please do not open public issues for vulnerabilities; follow
[`SECURITY.md`](SECURITY.md).
