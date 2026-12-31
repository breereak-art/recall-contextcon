import tempfile, unittest, shutil,json
from pathlib import Path
from unittest.mock import patch
import build_demo as demo

class Release(unittest.TestCase):
    def test_walkthrough_matches_archive(self):
        page=demo.render()
        self.assertEqual(page,(demo.root/'RECALL.html').read_text())
        self.assertEqual(page.count('class="scene"'),9)
        self.assertEqual(page.count('data-id="'),30)
        self.assertNotIn('fetch(',page)
    def test_wrong_remote_match_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'proof'
            shutil.copytree(demo.folder,folder)
            target=folder/'remote-verification.json'
            doc=json.loads(target.read_text())
            doc['reader']['exact_tickets'][0]='B1'
            target.write_text(json.dumps(doc))
            with patch.object(demo,'folder',folder),self.assertRaises(ValueError):
                demo.render()
    def test_wrong_approval_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'proof'
            shutil.copytree(demo.folder,folder)
            target=folder/'retrieval.json'
            target.write_text(target.read_text().replace('day 14','day 25'))
            with patch.object(demo,'folder',folder),self.assertRaises(ValueError):
                demo.render()
