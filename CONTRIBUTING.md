# Contributing

Thanks for helping improve GeoSource Watch. This project stays small on purpose. Prefer clear collectors, reviewed baselines, and tests that do not need the public internet.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

Requirements:

- Python 3.10 or newer
- network access only when you intentionally run live `snapshot` or `check`

## Project conventions

- Keep runtime dependencies minimal. Today that is mainly PyYAML.
- Match the existing package layout under `src/geosource_watch/`.
- Prefer simple collectors that return `SourceSnapshot`.
- Do not auto-commit baselines from CI.
- Avoid breaking the Action input contract unless the change is intentional and documented.

## Making a code change

1. Create or update tests under `tests/`.
2. Implement the change in the smallest relevant module.
3. Run `pytest -q`.
4. Update docs when behavior, inputs, or supported kinds change.
5. If starter sources or accepted schemas change, refresh `baselines/sources.baseline.json` after review.

Useful live commands:

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json

python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on breaking
```

## Adding a collector

1. Add a module under `src/geosource_watch/collectors/`.
2. Register it in `collectors/__init__.py`.
3. Cover success and failure paths with mocked HTTP in tests.
4. Document the new `kind` in:
   - `docs/configuration.md`
   - `docs/adding-a-source.md`
   - `docs/architecture.md` if the design impact is meaningful
5. Add an example source only when there is a stable public endpoint worth maintaining.

## Documentation

Docs live in `docs/` with an index at `docs/README.md`.

When you change user-facing behavior, update the matching page:

| Change | Update |
| --- | --- |
| CLI flags or exit codes | `docs/cli-reference.md` and root README if needed |
| Action inputs | `action.yml` descriptions and `docs/github-action.md` |
| Config shape | `docs/configuration.md` |
| New change kind | `docs/change-kinds.md` |
| New failure mode | `docs/troubleshooting.md` |

Write docs in plain language. Prefer short sentences and concrete commands. Keep examples copy-pasteable.

## Tests

Offline tests are the default. Mock `fetch_json`, `fetch_text`, or `collect_source` instead of hitting live providers.

Current coverage areas:

- compare behavior and rename detection
- collector parsing
- HTTP retries
- config loading and CLI round trips
- HIFLD and NIFC style migration fixtures

Run:

```bash
pytest -q
```

## Pull request expectations

- Explain why the change is needed.
- Note any Action or config contract impact.
- Include test updates for behavior changes.
- Include doc updates for operator-facing changes.
- If the baseline changed, say what schema acceptance you are making and why.

## Security and safety notes

- Do not commit API keys. Use `AFDC_API_KEY` in the environment.
- Do not add write operations against upstream providers.
- Treat public government endpoints respectfully. Keep sample fetches small.
