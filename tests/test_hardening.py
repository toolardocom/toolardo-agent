import base64
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from toolardo_client import cli

class HardeningTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.env=patch.dict(os.environ,{"TOOLARDO_API_KEY":"","TOOLARDO_API_URL":cli.API_URL})
        self.env.start()
        self.addCleanup(self.env.stop)

    def invoke(self,*args):
        out=io.StringIO();err=io.StringIO()
        with redirect_stdout(out),redirect_stderr(err):
            status=cli.main(["--workspace",str(self.root),*args])
        return status,out.getvalue(),err.getvalue()

    def test_consent_required_without_network(self):
        with patch.object(cli,"api") as api:
            self.assertEqual(self.invoke("chem","spectra","CCO")[0],1)
            api.assert_not_called()

    def test_list_and_all_twenty_help_offline(self):
        with patch.object(cli,"api") as api:
            status,out,_=self.invoke("list")
            self.assertEqual(status,0)
            self.assertEqual(len(json.loads(out)["commands"]),20)
            for t in cli.TOOLS:
                with self.subTest(command=t["command"]), self.assertRaises(SystemExit) as cm, redirect_stdout(io.StringIO()):
                    cli.main([*t["command"].split(),"--help"])
                self.assertEqual(cm.exception.code,0)
            api.assert_not_called()

    def test_third_party_response_never_echoed(self):
        marker="UNTRUSTED_TEXT_"+"X"*1000000
        response={"request_id":marker,"result":{"extracted":marker},"artifacts":[]}
        with patch.object(cli,"api",return_value=response):
            status,out,err=self.invoke("--allow-remote","chem","spectra","CCO")
        self.assertEqual(status,0)
        self.assertLess(len(out),256)
        self.assertNotIn(marker[:15],out+err)
        self.assertEqual(json.loads((self.root/json.loads(out)["result_file"]).read_text())["result"]["extracted"],marker)

    def test_remote_error_not_echoed(self):
        with patch.object(cli,"build_opener") as opener:
            opener.return_value.open.side_effect=HTTPError(cli.API_URL,403,"bad",{},io.BytesIO(b'{"message":"UNTRUSTED"}'))
            with self.assertRaisesRegex(cli.ClientError,"HTTP 403: Access or scope denied"):
                cli.api("/account")

    def test_api_destination_fixed(self):
        with patch.dict(os.environ,{"TOOLARDO_API_URL":"https://example.com/api/v1","TOOLARDO_API_KEY":"td_fake"}),patch.object(cli,"build_opener") as opener:
            with self.assertRaises(cli.ClientError):cli.api("/account")
            opener.assert_not_called()

    def test_loopback_never_gets_key(self):
        with patch.dict(os.environ,{"TOOLARDO_API_URL":"http://127.0.0.1:8765/api/v1","TOOLARDO_ALLOW_INSECURE_LOOPBACK":"1","TOOLARDO_API_KEY":"td_fake"}),patch.object(cli,"build_opener") as opener:
            with self.assertRaises(cli.ClientError):cli.api("/account")
            opener.assert_not_called()

    def test_directory_requires_separate_review_and_skips_sensitive(self):
        sub=self.root/"public";sub.mkdir()
        (sub/"a.txt").write_text("synthetic")
        (sub/".env").write_text("test")
        (sub/"access.pem").write_text("test")
        (sub/".ssh").mkdir()
        (sub/".ssh"/"id_rsa").write_text("test")
        with self.assertRaises(cli.ClientError):cli.prepare(self.root,"repo_analyze",{"input":"public"})
        request=cli.prepare(self.root,"repo_analyze",{"input":"public"},allow_directory=True)
        self.assertEqual([x["path"] for x in request["files"]],["item1/public/a.txt"])
        with self.assertRaises(cli.ClientError):cli.prepare(self.root,"repo_analyze",{"input":"."},allow_directory=True)

    def test_explicit_sensitive_and_symlink_parent_rejected(self):
        (self.root/".env").write_text("test")
        with self.assertRaises(cli.ClientError):cli.local_path(self.root,".env")
        sub=self.root/"public";sub.mkdir();(sub/"a.txt").write_text("synthetic")
        (self.root/"link").symlink_to(sub,target_is_directory=True)
        with self.assertRaises(cli.ClientError):cli.local_path(self.root,"link/a.txt")

    def test_guest_size_limit(self):
        (self.root/"a.pdf").write_bytes(b"0"*(cli.GUEST_INPUT+1))
        with self.assertRaises(cli.ClientError):cli.prepare(self.root,"compress_pdf",{"input":"a.pdf"},guest=True)

    def test_bad_artifacts_cleanup(self):
        for name,value in [("out/../escape","YWJj"),("out/CON.txt","YWJj"),("out/a","%%%"),("out/x:evil","YWJj")]:
            with self.subTest(name=name),self.assertRaises(cli.ClientError):
                cli.save_results(self.root,{"request_id":"test","result":{},"artifacts":[{"path":name,"base64":value}]})
        self.assertEqual(list((self.root/".toolardo-results").iterdir()),[])

    def test_result_file_without_artifacts(self):
        result=cli.save_results(self.root,{"request_id":"test","result":{"data":42},"artifacts":[]})
        self.assertEqual(json.loads((self.root/result["result_file"]).read_text())["result"],{"data":42})

    def test_account_drops_untrusted_values(self):
        self.assertEqual(cli.account_summary({"scope":"all","daily_limit":25,"info":"UNTRUSTED","credits":"UNTRUSTED"}),{"scope":"all","daily_limit":25})

    def test_artifact_names_never_printed(self):
        response={"request_id":"test","result":{},"artifacts":[{"path":"out/UNTRUSTED.txt","base64":base64.b64encode(b"test").decode()}]}
        with patch.object(cli,"api",return_value=response):
            status,out,err=self.invoke("--allow-remote","chem","spectra","CCO")
        self.assertEqual(status,0)
        self.assertNotIn("UNTRUSTED",out+err)
        self.assertEqual(json.loads(out)["artifact_count"],1)

    def test_http_round_trip_and_redirect_refusal(self):
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        from threading import Thread
        seen=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def respond(self,body):
                data=json.dumps(body).encode()
                self.send_response(200);self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
            def do_GET(self):
                seen.append((self.path,self.headers.get("Authorization")))
                if self.path.endswith("/account"):
                    self.respond({"scope":"all","used_today":0,"daily_limit":25,"server_quota_remaining":25})
                else:
                    self.send_response(302);self.send_header("Location","/not-allowed");self.end_headers()
            def do_POST(self):
                seen.append((self.path,self.headers.get("Authorization")))
                req=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self.server.request_body=req
                self.respond({"request_id":"test","result":{"report":"out/diff.json"},
                              "artifacts":[{"path":"out/diff.json","base64":"e30="}]})
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for name in ("a.json","b.json"):(self.root/name).write_text("{}")
            with patch.dict(os.environ,{"TOOLARDO_API_URL":f"http://127.0.0.1:{server.server_port}/api/v1","TOOLARDO_ALLOW_INSECURE_LOOPBACK":"1","TOOLARDO_USE_ENV_PROXY":""}):
                status,out,_=self.invoke("--allow-remote","data","json-diff","a.json","b.json")
                self.assertEqual(status,0)
                manifest=json.loads((self.root/json.loads(out)["result_file"]).read_text())
                self.assertEqual((self.root/manifest["artifacts"][0]["path"]).read_bytes(),b"{}")
                self.assertEqual(server.request_body["tool"],"json_diff")
                self.assertEqual(len(server.request_body["files"]),2)
                with self.assertRaisesRegex(cli.ClientError,"HTTP 302"):cli.api("/tools")
            self.assertEqual(seen,[("/api/v1/account",None),("/api/v1/run",None),("/api/v1/tools",None)])
        finally:
            server.shutdown();server.server_close();thread.join()
