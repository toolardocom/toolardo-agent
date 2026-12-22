"""Optional live smoke test; consumes one guest job. Synthetic inputs only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

@unittest.skipUnless(os.getenv("TOOLARDO_RUN_LIVE_TESTS")=="1","Set TOOLARDO_RUN_LIVE_TESTS=1 to use one hosted beta job")
class LiveTest(unittest.TestCase):
    def test_json_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"a.json").write_text('{"x":1}')
            (root/"b.json").write_text('{"x":2}')
            env=dict(os.environ);env.pop("TOOLARDO_API_KEY",None)
            result=subprocess.run([sys.executable,"-m","toolardo_client","--workspace",str(root),"--allow-remote","data","json-diff","a.json","b.json"],capture_output=True,text=True,check=True,env=env)
            data=json.loads((root/json.loads(result.stdout)["result_file"]).read_text())
            report=json.loads((root/data["artifacts"][0]["path"]).read_text())
            self.assertEqual(report["changes"],[{"op":"replace","path":"/x","before":1,"after":2}])

if __name__=="__main__":unittest.main()

