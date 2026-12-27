#!/usr/bin/env python3
"""
link_checker.py - Scan Markdown files for broken links.

Usage:
    python link_checker.py [path] [options]

Options:
    -r, --recursive       Scan directories recursively
    -i, --ignore-file     JSON file mapping filenames to lists of URLs to ignore
    -o, --output FILE     Write JSON output to this file instead of stdout
    -s, --skip-statuses   Comma-separated HTTP status codes treated as broken
    --skip-files          Comma-separated glob patterns of files to skip entirely
    -h, --help            Show this help message and exit
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    requests = None


# Markdown inline link: [text](url)
LINK_RE = re.compile(r"\[([^\[\]]*)\]\(([^)]+)\)")

# HTML anchor tag: <a href="url">
ANCHOR_RE = re.compile(r"<a\s+[^>]*href=\"([^\"]+)\"")

# Plain URL appearing on its own (optional catch-all)
URL_RE = re.compile(r"(https?://[^\s'\"<>]+)")


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Check Markdown files for broken links."
    )
    p.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to scan (default: current directory)",
    )
    p.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Scan directories recursively",
    )
    p.add_argument(
        "-i",
        "--ignore-file",
        metavar="JSON",
        help=(
            "Path to JSON file mapping filenames to lists of URLs to ignore. "
            'Format: {"README.md": ["url1", "url2"]}'
        ),
    )
    p.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="Write JSON output to this file instead of stdout",
    )
    p.add_argument(
        "-s",
        "--skip-statuses",
        default="404,500,502,503",
        help=(
            "Comma-separated HTTP status codes treated as broken. "
            "Default: 404,500,502,503"
        ),
    )
    p.add_argument(
        "--skip-files",
        default="",
        help='Comma-separated glob patterns of files to skip entirely (e.g. "README.md")',
    )
    return p.parse_args(argv)


def load_ignore_rules(ignore_file):
    """Load ignore rules JSON; return dict {filename_lower: [urls]}."""
    if not ignore_file or not os.path.isfile(ignore_file):
        return {}
    try:
        with open(ignore_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {k.lower(): [url.strip() for url in v] for k, v in data.items()}
    except Exception as e:
        print(f"Warning: could not load ignore file {ignore_file}: {e}", file=sys.stderr)
        return {}


def get_skip_files(skip_files_str):
    """Return a set of glob patterns of filenames to skip entirely."""
    if not skip_files_str:
        return set()
    return {p.strip() for p in skip_files_str.split(",") if p.strip()}


def is_file_skipped(basename, skip_files_set):
    """Check if *basename* matches any skip pattern."""
    for pat in skip_files_set:
        if Path(basename).match(pat):
            return True
    return False


def check_url(url, skip_statuses):
    """Check a single URL.

    Returns (url, is_broken, status_code_or_None, error_msg).
    """
    parsed = urlparse(url)
    if not parsed.scheme:
        # Relative link or reference - skip for now
        return url, False, None, "No scheme (relative link)"

    # Clean trailing punctuation often captured from markdown syntax
    url = url.rstrip(".,;:!)]}>\"'")

    try:
        if requests is not None:
            resp = requests.get(url, timeout=10, allow_redirects=True)
            status = resp.status_code
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                status = resp.getcode()
    except urllib.error.HTTPError as e:
        status = e.code
    except urllib.error.URLError as e:
        return url, True, None, str(e.reason)
    except Exception as e:
        return url, True, None, str(e)

    is_broken = status in skip_statuses
    return url, is_broken, status, ""


def find_markdown_files(path, recursive, skip_files_set):
    """Return list of .md file paths found under *path*."""
    md_files = []
    p = Path(path)
    if not p.exists():
        print(f"Path does not exist: {path}", file=sys.stderr)
        return md_files

    if p.is_file():
        if p.suffix.lower() == ".md" and not is_file_skipped(p.name, skip_files_set):
            md_files.append(str(p.resolve()))
        return md_files

    if recursive:
        for root, dirs, files in os.walk(p):
            # Skip directories that match skip_files patterns too
            dirs[:] = [d for d in dirs if not any(Path(d).match(pat) for pat in skip_files_set)]
            for fname in files:
                if fname.lower().endswith(".md") and not is_file_skipped(fname, skip_files_set):
                    md_files.append(os.path.join(root, fname))
    else:
        for entry in os.listdir(p):
            full = p / entry
            if full.is_file() and entry.lower().endswith(".md") and not is_file_skipped(entry, skip_files_set):
                md_files.append(str(full.resolve()))

    return md_files


def clean_url(url):
    """Clean a URL extracted from markdown: strip whitespace and trailing punctuation."""
    url = url.strip()
    # strip trailing punctuation that is not part of the URL
    url = url.rstrip(".,;:!)]}\"'")
    # strip enclosing angle brackets if any
    if url.startswith("<") and url.endswith(">"):
        url = url[1:-1]
    return url


def extract_links_from_file(filepath):
    """Read a markdown file and return list of link dicts."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        print(f"Warning: could not read {filepath}: {e}", file=sys.stderr)
        return []

    links = []

    # Markdown inline links: [text](url)
    seen_urls = set()
    for m in LINK_RE.finditer(text):
        url = clean_url(m.group(2))
        if url in seen_urls:
            continue
        seen_urls.add(url)
        links.append({"type": "markdown", "text": m.group(1).strip(), "url": url})

    # HTML anchor tags: <a href="url">
    for m in ANCHOR_RE.finditer(text):
        url = clean_url(m.group(1))
        if url in seen_urls:
            continue
        seen_urls.add(url)
        links.append({"type": "html-anchor", "text": "", "url": url})

    # Plain URLs not already captured
    for m in URL_RE.finditer(text):
        url = clean_url(m.group(1))
        if url in seen_urls or not url:
            continue
        seen_urls.add(url)
        links.append({"type": "plain-url", "text": url, "url": url})

    return links


def main(argv=None):
    args = parse_args(argv)

    try:
        skip_statuses = {int(s.strip()) for s in args.skip_statuses.split(",") if s.strip()}
    except ValueError:
        print(
            f"Error: --skip-statuses must be comma-separated integers. Got: {args.skip_statuses}",
            file=sys.stderr,
        )
        sys.exit(1)

    ignore_rules = load_ignore_rules(args.ignore_file) if args.ignore_file else {}
    skip_files_set = get_skip_files(args.skip_files)

    md_files = find_markdown_files(args.path, args.recursive, skip_files_set)

    results = {"files": [], "summary": {"total_files": 0, "total_links": 0, "broken_links": 0}}

    for fpath in md_files:
        basename = os.path.basename(fpath)
        lower_name = basename.lower()

        file_ignored = set(ignore_rules.get(lower_name, []))

        links = extract_links_from_file(fpath)
        broken = []

        for lnk in links:
            url = lnk["url"]
            if url in file_ignored:
                continue

            full_url, is_broken, status, error = check_url(url, skip_statuses)
            if is_broken:
                broken.append(
                    {
                        "url": full_url,
                        "status": status,
                        "error": error,
                        "link_type": lnk["type"],
                        "text": lnk.get("text", ""),
                    }
                )

        results["files"].append({"file": fpath, "broken_links": broken})
        results["summary"]["total_files"] += 1
        results["summary"]["total_links"] += len(links)
        results["summary"]["broken_links"] += len(broken)

    out_str = json.dumps(results, indent=2, ensure_ascii=False)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out_str)
            print(f"Output written to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(out_str)


if __name__ == "__main__":
    main()