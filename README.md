# reyd

`reyd` is a Blood tool for checking Markdown links. It scans repositories for broken links, supports ignore rules, validates relative files and anchors, detects reference links and images, checks HTTP URLs concurrently with retries, and writes JSON reports.

## Quickstart

Requirements: Blood 0.0.25, Clang 16+, and `curl`.

```sh
cd reyd
blood test
blood run -- . --recursive \
  --ignore-file ignore_rules.json \
  --skip-statuses 404,500,502,503 \
  --output report.json
```

The command exits with status `1` when broken links are found. See the [reyd documentation](reyd/README.md) for all options, ignore rules, and the JSON report format.

## GitHub Action

The [reyd workflow](.github/workflows/reyd.yml) runs on pushes, pull requests, and a daily schedule. It installs Blood, runs the package checks, scans the repository, uploads the JSON report, and fails when broken links are found.
