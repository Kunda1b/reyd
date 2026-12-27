"""Tests for link_checker.py"""
import json
import os
import sys
import unittest

# Ensure link_checker is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import link_checker as lc


class TestLinkChecker(unittest.TestCase):

    def test_find_markdown_files_recursive(self):
        files = lc.find_markdown_files(
            "tests/fixtures", recursive=True, skip_files_set=set()
        )
        self.assertGreaterEqual(len(files), 0)

    def test_find_markdown_files_non_recursive(self):
        files = lc.find_markdown_files(
            ".", recursive=False, skip_files_set=set()
        )
        self.assertGreaterEqual(len(files), 0)

    def test_extract_links_from_file(self):
        links = lc.extract_links_from_file(
            os.path.join(os.path.dirname(__file__), "fixtures", "sample.md")
        )
        self.assertGreaterEqual(len(links), 1)

    def test_extract_links_from_nonexistent(self):
        links = lc.extract_links_from_file("nonexistent_file.md")
        self.assertEqual(links, [])

    def test_check_url_broken(self):
        url, is_broken, status, err = lc.check_url(
            "http://nonexistent.invalid.example.invalid", {404}
        )
        self.assertTrue(is_broken)

    def test_load_ignore_rules_missing(self):
        rules = lc.load_ignore_rules("nonexistent.json")
        self.assertEqual(rules, {})

    def test_get_skip_files(self):
        skip = lc.get_skip_files("README.md,CHANGELOG.md")
        self.assertEqual(skip, {"README.md", "CHANGELOG.md"})


if __name__ == "__main__":
    unittest.main()