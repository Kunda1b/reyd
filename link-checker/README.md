# Blood link checker

A Markdown link checker written in [Blood](https://github.com/anomalyco/blood). It scans Markdown files for broken links, supports per-file ignore rules, and writes a JSON report.

## Requirements

- Blood 0.0.25 or a compatible newer pre-alpha toolchain
- Clang 16+ for native builds
- `curl` for HTTP status checks

Install Blood with the official installer:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh
export PATH="$HOME/.blood/bin:$PATH"
```

Blood is early pre-alpha. Its TLS and cryptography are unaudited; this checker uses the system `curl` for network requests.

## Run

From this directory:

```sh
blood test
blood run -- . --recursive \
  --ignore-file ignore_rules.json \
  --skip-statuses 404,500,502,503 \
  --skip-files node_modules,target \
  --output report.json
```

The command exits with status `1` when broken links are found and status `2` for invalid arguments or input errors.

### Options

- `[path]`: Markdown file or directory to scan; defaults to `.`.
- `-r`, `--recursive`: scan directories recursively.
- `-i`, `--ignore-file JSON`: load per-file URL ignore rules.
- `-o`, `--output FILE`: write the JSON report to a file instead of stdout.
- `-s`, `--skip-statuses`: comma-separated HTTP statuses treated as broken; defaults to `404,500,502,503`.
- `--skip-files`: comma-separated file and directory names to skip. `.git`, `.blood`, `node_modules`, and `target` are always skipped.
- `-h`, `--help`: show usage.

Relative links, fragments, and non-HTTP schemes are not requested. Markdown links, HTML anchors, and plain HTTP(S) URLs are detected and deduplicated.

## Ignore rules

`ignore_rules.json` maps Markdown file names to URLs that should not be checked:

```json
{
  "README.md": [
    "https://example.com/broken"
  ]
}
```

## JSON report

```json
{
  "files": [
    {
      "file": "README.md",
      "broken_links": [
        {
          "url": "https://example.com/broken",
          "status": 404,
          "error": "",
          "link_type": "markdown",
          "text": "Broken link"
        }
      ]
    }
  ],
  "summary": {
    "total_files": 1,
    "total_links": 1,
    "broken_links": 1
  }
}
```

## GitHub Action

`.github/workflows/link-checker.yml` installs Blood, runs the checker on pushes, pull requests, and a daily schedule, uploads the JSON report, and fails when broken links are found.
