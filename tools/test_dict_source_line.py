"""What a reader is told about each source on a dictionary page (layouts/partials/dict-source.html).

Renders the real partial in a throwaway Hugo site, no network. The words are Max's: a change to one
of these lines is his to approve.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

PARTIAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "layouts", "partials", "dict-source.html")
URL = "https://atlas.example/techniques/AML.T0051"
ARCHIVE = "https://web.archive.org/web/20231221213340/" + URL


def line(status):
    """The <li> a reader gets for one source whose health record has this status."""
    with tempfile.TemporaryDirectory() as top:
        for sub in ("layouts/partials", "data", "content"):
            os.makedirs(os.path.join(top, sub))
        shutil.copy(PARTIAL, os.path.join(top, "layouts", "partials"))
        health = {"sources": {URL: {"status": status, "checked_at": "2026-12-23T12:20:02Z",
                                    "wayback_url": ARCHIVE, "wayback_timestamp": "20231221213340"}}}
        for path, text in (("hugo.yaml", 'baseURL: "https://x.example/"\ndisableKinds: [rss, sitemap, taxonomy, term, "404"]\n'),
                           ("data/source_health.json", json.dumps(health)),
                           ("layouts/index.html", '{{ partial "dict-source.html" (dict "source" (dict "url" "%s" '
                                                  '"title" "AML.T0051")) }}' % URL)):
            with open(os.path.join(top, path), "w") as fh:
                fh.write(text)
        subprocess.run(["hugo", "--quiet", "--source", top], check=True, capture_output=True, timeout=60)
        with open(os.path.join(top, "public", "index.html")) as fh:
            return fh.read()


def words(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


@unittest.skipUnless(shutil.which("hugo"), "hugo is not installed")
class SourceLine(unittest.TestCase):
    def test_a_page_the_check_cannot_judge_keeps_its_own_link(self):
        """Two kinds of site get this status: one that redirects a checker to itself, and one that answers
        every address with an empty app page (atlas.mitre.org). The line has to be true of both."""
        html = line("unverifiable")
        self.assertIn(f'<a href="{URL}">AML.T0051</a>', html)
        self.assertNotIn("dead", words(html))
        self.assertIn("not checked: an automated check cannot tell whether this page works", words(html))

    def test_a_dead_page_links_its_archived_copy(self):
        html = line("dead")
        self.assertIn(f'<a href="{ARCHIVE}" rel="nofollow">AML.T0051</a>', html)
        self.assertIn("dead, archived copy from 2023-12-21", words(html))

    def test_a_refusal_and_a_robots_rule_are_told_apart(self):
        self.assertIn("the site refuses automated checks", words(line("blocked")))
        self.assertIn("the site asks automated checkers not to", words(line("robots")))


if __name__ == "__main__":
    unittest.main()
