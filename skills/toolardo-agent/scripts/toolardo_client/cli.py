"""Minimal HTTPS client using only the Python standard library."""
from __future__ import annotations
import argparse
import base64
import json
import re
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
from urllib.error import HTTPError,URLError
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler
from . import __version__

TOOLS=json.loads(Path(__file__).with_name("tools.json").read_text())
INPUT_KEYS={"input","inputs","before","after","country_db"}
MAX_INPUT=8*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_FILES=256
API_URL='https://mcp.toolardo.com/api/v1'
GUEST_INPUT=2*1024*1024
GUEST_FILES=32
GUEST_BODY=3*1024*1024
SKIP_DIRS={".git",".svn",".hg","node_modules",".venv","venv","__pycache__",".toolardo-output",".toolardo-results"}
SKIP_FILES={".env","id_rsa","id_ed25519","credentials","credentials.json","secrets.json","private.key","config.json.bak"}
SENSITIVE_SUFFIXES={".pem",".key",".p12",".pfx",".kdbx",".keystore"}
SAFE_NAME=re.compile(r"^[^/\\:\x00-\x1f\x7f]+$")
def sensitive(name):
    low=name.lower()
    return low in SKIP_FILES or low.startswith((".env.","id_rsa.","id_ed25519.")) or Path(low).suffix in SENSITIVE_SUFFIXES

def safe_component(name):
    return (isinstance(name,str) and len(name)<=180 and name not in ("",".","..")
            and bool(SAFE_NAME.fullmatch(name)) and not name.endswith((" ","."))
            and name.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}
            and not any(c in name for c in '<>"|?*'))

class ClientError(Exception):pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):
        return None

def api(path,body=None):
    url=os.getenv("TOOLARDO_API_URL",API_URL).rstrip("/")
    p=urlsplit(url)
    local=p.scheme=="http" and p.hostname in {"127.0.0.1","::1","localhost"} and os.getenv("TOOLARDO_ALLOW_INSECURE_LOOPBACK")=="1"
    if url!=API_URL and not (local and p.path=="/api/v1" and not p.username and not p.password and not p.query and not p.fragment):
        raise ClientError("Unsupported API destination")
    key=os.getenv("TOOLARDO_API_KEY","")
    if local and key:raise ClientError("API keys are not sent to loopback test servers")
    if key and (not key.startswith("td_") or len(key)>120 or not key.isascii() or any(c.isspace() for c in key)):raise ClientError("Invalid Toolardo API key format")
    data=json.dumps(body,ensure_ascii=False,separators=(",",":")).encode("utf-8") if body is not None else None
    if data and len(data)>(12*1024*1024 if key else GUEST_BODY):raise ClientError("Request exceeds the applicable body limit")
    req=Request(url+path,data=data,headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"Toolardo-CLI/"+__version__})
    if key:req.add_header("Authorization","Bearer "+key)
    # By default, do not send traffic through environment-configured proxies.
    # Restricted agent networks may require a trusted HTTPS CONNECT proxy.
    # Explicit opt-in retains TLS verification and the no-redirect policy.
    proxy=ProxyHandler() if os.getenv("TOOLARDO_USE_ENV_PROXY")=="1" else ProxyHandler({})
    opener=build_opener(proxy,NoRedirect())
    def decode(r):
        raw=r.read(24*1024*1024+1)
        if len(raw)>24*1024*1024:raise ClientError("API response too large")
        try:
            result=json.loads(raw)
            if not isinstance(result,dict):raise ValueError()
            return result
        except (ValueError,RecursionError):raise ClientError("API returned invalid JSON") from None
    try:
        with opener.open(req,timeout=120) as r:return decode(r)
    except HTTPError as e:
        messages={400:"Invalid request",401:"Authentication required or invalid",402:"Trial or credits unavailable",403:"Access or scope denied",413:"Upload limit exceeded",415:"Invalid content type",422:"Processing failed",429:"Quota or rate limit",503:"Service busy or disabled"}
        raise ClientError(f"HTTP {e.code}: {messages.get(e.code,'Request failed')}") from None
    except (URLError,TimeoutError):raise ClientError("Unable to reach Toolardo API; check connection or try later") from None

def local_path(root,value):
    p=Path(value).expanduser()
    if not p.is_absolute():p=root/p
    # Reject symlinks at every component, rather than only resolved escapes.
    try:relative=p.relative_to(root)
    except ValueError:raise ClientError("Input outside selected workspace") from None
    if not relative.parts or ".." in relative.parts:
        raise ClientError("Select a file or subdirectory, not the workspace root")
    cur=root
    for part in relative.parts:
        if not safe_component(part) or sensitive(part) or part.startswith(".") or part in SKIP_DIRS:
            raise ClientError("Hidden, sensitive or unsafe input path")
        cur=cur/part
        if cur.is_symlink():raise ClientError("Symbolic links are not uploaded")
    p=cur.resolve(strict=True)
    if not p.is_relative_to(root):raise ClientError("Input outside selected workspace")
    return p

def prepare(root,name,args,allow_directory=False,guest=False):
    files=[];dirs=[];total=0;mapping={}
    limit=GUEST_INPUT if guest else MAX_INPUT
    entries=GUEST_FILES if guest else MAX_FILES
    def check_entry():
        if len(files)+len(dirs)>=entries:raise ClientError("Too many files or directories")
    def pack_file(p,remote):
        nonlocal total
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not stat.S_ISREG(p.stat().st_mode):
            raise ClientError("Only regular files inside the workspace can be uploaded")
        if not safe_component(p.name) or sensitive(p.name) or p.name.startswith("."):
            raise ClientError("Hidden, sensitive or unsafe file name")
        check_entry()
        if p.stat().st_size>limit-total:raise ClientError("Combined inputs exceed the applicable upload limit")
        flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0)
        with os.fdopen(os.open(p,flags),"rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ClientError("Only regular files can be uploaded")
            data=f.read(limit-total+1)
        total+=len(data)
        if total>limit:raise ClientError("Combined inputs exceed the applicable upload limit")
        files.append({"path":remote,"base64":base64.b64encode(data).decode("ascii")})
    def upload(value):
        p=local_path(root,value)
        if p in mapping:return mapping[p]
        remote=f"item{len(mapping)+1}/"+p.name
        mapping[p]=remote
        if p.is_file():pack_file(p,remote)
        elif p.is_dir():
            if not allow_directory:raise ClientError("Directory upload requires --allow-directory and prior review")
            check_entry();dirs.append(remote)
            for folder,subdirs,names in os.walk(p,followlinks=False):
                here=Path(folder)
                subdirs[:]=sorted(x for x in subdirs if not x.startswith(".") and x not in SKIP_DIRS and not sensitive(x) and not (here/x).is_symlink())
                for d in subdirs:
                    if not safe_component(d):raise ClientError("Unsafe directory name")
                    check_entry();dirs.append(remote+"/"+(here/d).relative_to(p).as_posix())
                for n in sorted(names):
                    src=here/n
                    if n.startswith(".") or sensitive(n) or src.is_symlink():continue
                    pack_file(src,remote+"/"+src.relative_to(p).as_posix())
        else:raise ClientError("Expected a file or directory")
        return remote
    remote_args=dict(args)
    for k,v in args.items():
        if k in INPUT_KEYS and v:
            remote_args[k]=[upload(x) for x in v] if isinstance(v,list) else upload(v)
    for k in ("output","json_output","searchable_pdf"):
        v=remote_args.get(k)
        if isinstance(v,str) and v and not safe_component(v):
            raise ClientError("Output names must be plain file names")
    return {"tool":name,"arguments":remote_args,"files":files,"directories":dirs}

def make_output(root):
    base=root/".toolardo-results"
    if base.is_symlink():raise ClientError("Output location cannot be a symlink")
    base.mkdir(mode=0o700,exist_ok=True)
    if not base.is_dir() or not base.resolve().is_relative_to(root):raise ClientError("Invalid output directory")
    return Path(tempfile.mkdtemp(prefix="job-",dir=base))

def write_private(path,data):
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
        f.write(data)

def save_results(root,response):
    if not isinstance(response,dict) or not {"result","artifacts","request_id"}<=response.keys() or "error" in response:
        raise ClientError("Invalid API result")
    artifacts=response["artifacts"]
    if not isinstance(artifacts,list) or len(artifacts)>MAX_FILES:raise ClientError("Invalid API artifacts")
    result={"result":response["result"],"request_id":response["request_id"],"artifacts":[]}
    out=make_output(root);total=0;path_map={}
    try:
        for a in artifacts:
            if not isinstance(a,dict) or not {"path","base64"}<=a.keys():raise ClientError("Invalid artifact")
            p=a["path"]
            if not isinstance(p,str) or not all(safe_component(x) for x in p.split("/")) or len(p)>512:
                raise ClientError("Unsafe artifact name")
            if p.split("/")[0] not in ("out",".toolardo-output") or "/" not in p:
                raise ClientError("Unexpected artifact location")
            if not isinstance(a["base64"],str) or len(a["base64"])>((MAX_OUTPUT+2)//3)*4:raise ClientError("Oversized artifact")
            try:data=base64.b64decode(a["base64"],validate=True)
            except (ValueError,TypeError):raise ClientError("Invalid artifact data") from None
            total+=len(data)
            if total>MAX_OUTPUT:raise ClientError("Combined output exceeds 8 MiB")
            # Reserve original names in a separate tree; never execute any artifact.
            dest=out/p
            dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            write_private(dest,data)
            local=dest.relative_to(root).as_posix();path_map[p]=local
            result["artifacts"].append({"remote_path":p,"path":local,"bytes":len(data)})
        def rewrite(obj):
            if isinstance(obj,str):return path_map.get(obj,obj)
            if isinstance(obj,dict):return {k:rewrite(v) for k,v in obj.items()}
            if isinstance(obj,list):return [rewrite(v) for v in obj]
            return obj
        result["result"]=rewrite(result["result"])
        report=out/"result.json"
        write_private(report,json.dumps(result,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode())
    except Exception:
        shutil.rmtree(out)
        raise
    # Only client-generated fields reach stdout; remote text and names stay on disk.
    return {"ok":True,"result_file":report.relative_to(root).as_posix(),
            "artifact_count":len(artifacts),"artifact_bytes":total}

def account_summary(response):
    # No server-controlled strings, tokens, raw schemas or arbitrary objects on stdout.
    out={}
    for key in ("used_today","daily_limit","server_quota_remaining","credits","credit_balance","credits_remaining","remaining","trial_days_remaining","guest","authenticated"):
        value=response.get(key)
        if type(value) in (bool,int,float) and (type(value) is bool or abs(value)<=10**15):
            out[key]=value
    if response.get("scope") in ("all","chem","smiles","none","fileless"):
        out["scope"]=response["scope"]
    return out

def parser():
    p=argparse.ArgumentParser(prog="toolardo",description="Toolardo remote API CLI. Key optional during public beta. Requires internet access. Explicit local inputs are uploaded.")
    p.add_argument("--version",action="version",version=__version__)
    p.add_argument("--workspace",default=os.getenv("TOOLARDO_WORKSPACE",os.getcwd()),help="Existing directory for local inputs and outputs")
    sub=p.add_subparsers(dest="group",required=True)
    cat=sub.add_parser("list",help="List the 20 local command names; no network")
    cat.add_argument("--live",action="store_true",help="Save the current remote catalog to disk")
    p.add_argument("--allow-remote",action="store_true",help="Confirm authorized hosted execution for this job")
    p.add_argument("--allow-directory",action="store_true",help="Confirm reviewed directory input")
    sub.add_parser("account",help="Check trial, daily quota and credits")
    groups={}
    for t in TOOLS:
        g,c=t["command"].split()
        if g not in groups:groups[g]=sub.add_parser(g).add_subparsers(dest="command",required=True)
        cmd=groups[g].add_parser(c,help=t["title"],description=t["description"])
        for n,f in t["arguments"].items():
            if n in {"verify","checkpoint","backend","threads"}:continue # remote restrictions
            kind=f["type"];opts={}
            if kind=="bool":opts["action"]=argparse.BooleanOptionalAction
            else:opts["type"]=int if kind=="int" else str
            if kind=="list":opts["nargs"]="+"
            if "choices" in f:opts["choices"]=f["choices"]
            if f["required"]:cmd.add_argument(n,**opts)
            else:cmd.add_argument("--"+n.replace("_","-"),dest=n,default=f["default"],**opts)
        cmd.set_defaults(tool=t["name"])
    return p

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0]=="paid":
        from .paid import main as paid_main
        return paid_main(argv[1:])
    a=parser().parse_args(argv)
    try:
        if a.group=="list" and not a.live:
            res={"commands":[t["command"] for t in TOOLS]}
        elif a.group=="account":
            res=account_summary(api("/account"))
        else:
            root=Path(a.workspace).expanduser().resolve(strict=True)
            if not root.is_dir():raise ClientError("Workspace must be a directory")
            if a.group=="list":
                out=make_output(root)
                report=out/"catalog.json"
                try:write_private(report,json.dumps(api("/tools"),ensure_ascii=True,allow_nan=False,separators=(",",":")).encode())
                except Exception:
                    shutil.rmtree(out);raise
                res={"ok":True,"catalog_file":report.relative_to(root).as_posix()}
            else:
                if not a.allow_remote:raise ClientError("Hosted execution requires explicit --allow-remote")
                t=next(t for t in TOOLS if t["name"]==a.tool)
                args={n:getattr(a,n) for n in t["arguments"] if hasattr(a,n)}
                guest=not os.getenv("TOOLARDO_API_KEY")
                if guest and any(args.get(k) for k in INPUT_KEYS):
                    account=api("/account")
                    if account.get("scope")!="all":
                        raise ClientError("Guest file uploads are disabled. No file sent.")
                    if account.get("used_today",0)>=account["daily_limit"] or account.get("server_quota_remaining",0)<1:
                        raise ClientError("Guest quota exhausted. No file sent.")
                if guest and len(args.get("smiles",""))>128:
                    raise ClientError("Guest SMILES length exceeds 128 characters")
                res=save_results(root,api("/run",prepare(root,a.tool,args,a.allow_directory,guest)))
        print(json.dumps(res,ensure_ascii=True,separators=(",",":"),allow_nan=False));return 0
    except ClientError as e:
        print(json.dumps({"error":str(e)},ensure_ascii=True),file=sys.stderr);return 1
    except (OSError,ValueError,KeyError,TypeError,RecursionError):
        # Never echo untrusted names, server text, or environment/credential values.
        print('{"error":"Invalid input, response, or local filesystem operation"}',file=sys.stderr);return 1

