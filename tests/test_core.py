import base64
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from toolardo_client import cli

class ClientCoreTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(cli.TOOLS), 20)
        self.assertEqual(len({t["name"] for t in cli.TOOLS}),20)
        self.assertEqual(cli.parser().parse_args(["data","json-diff","a.json","b.json"]).tool,"json_diff")

    def test_prepare_explicit_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            (root/"a.json").write_text('{"x":1}')
            (root/"b.json").write_text('{"x":2}')
            result=cli.prepare(root,"json_diff",{"before":"a.json","after":"b.json"})
            self.assertEqual(result["tool"],"json_diff")
            self.assertEqual([base64.b64decode(f["base64"]) for f in result["files"]],[b'{"x":1}',b'{"x":2}'])
            self.assertEqual(set(result["arguments"].values()),{f["path"] for f in result["files"]})

    def test_reject_outside_workspace(self):
        with tempfile.TemporaryDirectory() as outer:
            parent=Path(outer).resolve()
            root=parent/"work";root.mkdir()
            (parent/"outside.txt").write_text("synthetic")
            with self.assertRaises(cli.ClientError):cli.local_path(root,"../outside.txt")

    def test_artifact_contents_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            raw=b'{"x":2}'
            result=cli.save_results(root,{"request_id":"test","result":{"report":"out/diff.json"},"artifacts":[{"path":"out/diff.json","base64":base64.b64encode(raw).decode()}]})
            result=json.loads((root/result["result_file"]).read_text())
            artifact=root/result["artifacts"][0]["path"]
            self.assertEqual(artifact.read_bytes(),raw)
            self.assertEqual(result["result"]["report"],result["artifacts"][0]["path"])

    def test_reject_traversal_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            with self.assertRaises(cli.ClientError):
                cli.save_results(root,{"request_id":"test","result":{},"artifacts":[{"path":"out/../escape","base64":"YWJj"}]})
            self.assertFalse((root/"escape").exists())

    def test_opt_in_env_proxy(self):
        for opt,expected in (("",({},)),("1",())):
            with self.subTest(opt=opt), patch.dict(os.environ,{"TOOLARDO_USE_ENV_PROXY":opt,"TOOLARDO_API_KEY":"","TOOLARDO_API_URL":"https://mcp.toolardo.com/api/v1"}), patch.object(cli,"ProxyHandler") as proxy, patch.object(cli,"build_opener") as build:
                response=build.return_value.open.return_value.__enter__.return_value
                response.read.return_value=b'{"ok":true}'
                self.assertEqual(cli.api("/account"),{"ok":True})
                proxy.assert_called_once_with(*expected)
                self.assertIsInstance(build.call_args.args[1],cli.NoRedirect)

    def test_no_upload_when_guest_quota_exhausted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/"a.json").write_text('{}');(root/"b.json").write_text('{}')
            with patch.dict(os.environ,{"TOOLARDO_API_KEY":""}), patch.object(cli,"api",return_value={"scope":"all","used_today":25,"daily_limit":25,"server_quota_remaining":10}) as api:
                with patch("sys.stderr"):
                    code=cli.main(["--workspace",str(root),"--allow-remote","data","json-diff","a.json","b.json"])
                self.assertEqual(code,1);api.assert_called_once_with("/account")

if __name__=="__main__":unittest.main()

