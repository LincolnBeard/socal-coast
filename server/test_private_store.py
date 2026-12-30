#!/usr/bin/env python3
"""Check-ins and feedback go to the private repo or nowhere.

Run: cd server && python3 -m unittest test_private_store -v
"""
import importlib.util
import os
import unittest
import urllib.error
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = {"SOCAL_FEEDBACK_GITHUB_TOKEN": "t"}
NEW = {**OLD, "SOCAL_PRIVATE_REPO": "someone/private",
       "SOCAL_PRIVATE_GITHUB_TOKEN": "p"}


def load(name):
    spec = importlib.util.spec_from_file_location(
        name + "_api", os.path.join(HERE, "api", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PrivateStore(unittest.TestCase):
    def save(self, name, env):
        api, calls = load(name), []

        def gh(method, url, token, payload=None):
            calls.append((method, url, token))
            if method == "GET":
                raise urllib.error.HTTPError(url, 404, "none", {}, None)
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(api, "_gh", gh):
            return api.append_record({"spot": "X", "rating": "right"}), calls

    def test_private_repo_only(self):
        for name in ("checkin", "feedback"):
            with self.subTest(name):
                stored, calls = self.save(name, NEW)
                self.assertTrue(stored)
                for _, url, token in calls:
                    self.assertIn("/repos/someone/private/", url)
                    self.assertEqual(token, "p")

    def test_nothing_is_written_without_a_private_store(self):
        public = {**NEW, "SOCAL_PRIVATE_REPO": "lincolnbeard/socal-coast"}
        for name in ("checkin", "feedback"):
            for env in (OLD, public, {**OLD, "SOCAL_PRIVATE_REPO": "a/b"}):
                with self.subTest(name=name, env=env):
                    self.assertEqual(self.save(name, env), (False, []))


if __name__ == "__main__":
    unittest.main()
