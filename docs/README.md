# GeoSource Watch documentation

This folder is the operator and maintainer guide for GeoSource Watch.

Start with the root [README](../README.md) if you only need install and a first successful check. Use the pages below when you are wiring CI, adding sources, or responding to drift.

## Guides

| Doc | When to read it |
| --- | --- |
| [Architecture](architecture.md) | You want to understand collectors, baselines, and compare flow |
| [Configuration](configuration.md) | You need to edit `sources.yaml` or read a baseline file |
| [CLI reference](cli-reference.md) | You are running `snapshot` or `check` locally |
| [GitHub Action](github-action.md) | You are scheduling or publishing the Action |
| [Adding a source](adding-a-source.md) | You are onboarding a new public feed |
| [Starter sources](sources.md) | You want details on the shipped FEMA, NIFC, EPA, and NREL feeds |
| [Change kinds](change-kinds.md) | A report came back and you need to triage it |
| [Migration playbook](migration-playbook.md) | You are converting a finding into consumer work |
| [Troubleshooting](troubleshooting.md) | A source is unavailable or the job is noisy |

## Suggested reading paths

### First-time operator

1. Root README quick start
2. [Configuration](configuration.md)
3. [GitHub Action](github-action.md)
4. [Troubleshooting](troubleshooting.md)

### Data engineer responding to drift

1. [Change kinds](change-kinds.md)
2. [Migration playbook](migration-playbook.md)
3. [Adding a source](adding-a-source.md) if the feed itself moved

### Contributor changing the tool

1. [Architecture](architecture.md)
2. [CONTRIBUTING.md](../CONTRIBUTING.md)
3. [CLI reference](cli-reference.md)

## Source of truth in the repo

- Runtime source list: `config/sources.yaml`
- Reviewed metadata snapshot: `baselines/sources.baseline.json`
- Action contract: `action.yml`
- Python package: `src/geosource_watch/`
