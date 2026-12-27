# reyd link checker

The `reyd` package is a Markdown link checker written in [Blood](https://github.com/anomalyco/blood). It scans Markdown files for broken links, supports per-file ignore rules, and writes a JSON report.

## Features

- Detects Markdown links, images, reference definitions, HTML anchors/images, and plain HTTP(S) URLs.
- Validates relative file links and Markdown heading anchors.
- Checks HTTP URLs concurrently with connection timeouts and retries.
- Supports per-file URL ignore rules and file/directory skip names.
- Writes structured JSON errors for HTTP, network, missing-file, and missing-anchor failures.

## Requirements

- Blood 0.0.25 or a compatible newer pre-alpha toolchain
- Clang 16+ for native builds
- `curl` for HTTP status checks

Install Blood with the official installer:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.25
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

The command exits with status `1` when broken links are found and status `2` for invalid arguments or input errors. HTTP checks run eight at a time with two retries.

### Options

- `[path]`: Markdown file or directory to scan; defaults to `.`.
- `-r`, `--recursive`: scan directories recursively.
- `-i`, `--ignore-file JSON`: load per-file URL ignore rules.
- `-o`, `--output FILE`: write the JSON report to a file instead of stdout.
- `-s`, `--skip-statuses`: comma-separated HTTP statuses treated as broken; defaults to `404,500,502,503`.
- `--skip-files`: comma-separated file and directory names to skip. `.git`, `.blood`, `node_modules`, and `target` are always skipped.
- `-h`, `--help`: show usage.

Non-HTTP schemes such as `mailto:` are skipped. Relative links are resolved from the Markdown file’s directory, and `#anchor` links are checked against ATX headings.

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
          "error": {
            "kind": "http-status",
            "message": "HTTP 404"
          },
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

`error` is `null` for successful checks. Local failures use kinds such as `missing-file`, `missing-anchor`, `io`, `network`, `timeout`, and `invalid-response`.

## GitHub Action

The [root workflow](../.github/workflows/link-checker.yml) installs Blood, runs `blood check`, `blood lint`, `blood test`, and a native build, scans the repository with the built binary, uploads the JSON report, and fails when broken links are found.
