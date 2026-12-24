"""hugo.yaml has to load in the Hugo that is installed, or no build starts. No network, no theme needed."""
import os
import shutil
import subprocess
import tempfile
import unittest

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hugo.yaml")


@unittest.skipUnless(shutil.which("hugo"), "hugo is not installed")
class SiteConfig(unittest.TestCase):
    def test_hugo_accepts_every_key(self):
        """Hugo 0.173 fails a build that still sets languageCode (removed; the key is locale since 0.158)."""
        with tempfile.TemporaryDirectory() as top:
            shutil.copy(CONFIG, top)
            os.makedirs(os.path.join(top, "themes", "MaxDraco"))
            os.makedirs(os.path.join(top, "layouts"))
            for name in ("index.html", "index.searchindex.json"):
                with open(os.path.join(top, "layouts", name), "w") as fh:
                    fh.write("{{ site.Language.Locale }}")
            r = subprocess.run(["hugo", "--source", top], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, "\n".join(ln for ln in (r.stdout + r.stderr).splitlines() if "ERROR" in ln))
            with open(os.path.join(top, "public", "index.html")) as fh:
                self.assertEqual(fh.read(), "en-us")


if __name__ == "__main__":
    unittest.main()
