"""Unit tests for the signed hosted client's reviewed PDF workflow."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("hosted", Path(__file__).resolve().parents[1] / "skills/toolardo-agent/scripts/hosted.py")
hosted = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hosted)

class HostedPresetTests(unittest.TestCase):
    def test_uses_only_selected_files(self):
        names = ["first.pdf", "second.PDF"]
        workflow = hosted.reviewed_preset("pdf-to-excel", names, "pdf-to-excel")
        self.assertEqual(workflow[0], {"op": "upload", "target": {"selector": "#fileInput"}, "files": names})
        self.assertEqual(workflow[1]["target"], {"selector": "#runButton"})
        self.assertEqual(workflow[1]["op"], "download")
    def test_other_tool_rejected(self):
        with self.assertRaises(hosted.ClientError):
            hosted.reviewed_preset("pdf-to-word", ["first.pdf"], "pdf-to-excel")
    def test_non_pdf_or_empty_rejected(self):
        for names in ([], ["example.txt"], ["valid.pdf", "bad.exe"]):
            with self.subTest(names=names), self.assertRaises(hosted.ClientError):
                hosted.reviewed_preset("pdf-to-excel", names, "pdf-to-excel")

if __name__ == "__main__":
    unittest.main()
