"""Minimal HTTPS client using only the Python standard library."""
from __future__ import annotations
import argparse
import base64
import json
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
SKIP_DIRS={".git",".svn",".hg","node_modules",".venv","venv","__pycache__",".toolardo-output",".toolardo-results"}
SKIP_FILES={".env",".env.local",".env.production",".env.development","id_rsa","id_ed25519"}

class ClientError(Exception):pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):
        return None

def api(path,body=None):
    url=os.getenv("TOOLARDO_API_URL","https://mcp.toolardo.com/api/v1").rstrip("/")
    p=urlsplit(url)
    local=p.scheme=="http" and p.hostname in {"127.0.0.1","::1","localhost"} and os.getenv("TOOLARDO_ALLOW_INSECURE_LOOPBACK")=="1"
    if (p.scheme!="https" and not local) or not p.hostname or p.username or p.password or p.query or p.fragment:
        raise ClientError("API URL must be HTTPS (local loopback tests excepted)")
    key=os.getenv("TOOLARDO_API_KEY","")
    if key and (not key.startswith("td_") or len(key)>120 or not key.isascii() or any(c.isspace() for c in key)):raise ClientError("Invalid Toolardo API key format")
    data=json.dumps(body,ensure_ascii=False,separators=(",",":")).encode("utf-8") if body is not None else None
    if data and len(data)>12*1024*1024:raise ClientError("Request exceeds the 12 MiB limit")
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
        try:return json.loads(raw)
        except ValueError:raise ClientError("API returned invalid JSON") from None
    try:
        with opener.open(req,timeout=120) as r:return decode(r)
    except HTTPError as e:
        try:d=decode(e);msg=str(d.get("message",d.get("error","Request failed")))[:500]
        except Exception:msg="Request failed"
        raise ClientError(f"HTTP {e.code}: {msg}") from None
    except (URLError,TimeoutError):raise ClientError("Unable to reach Toolardo API; check connection or try later") from None

def local_path(root,value):
    p=Path(value).expanduser()
    if not p.is_absolute():p=root/p
    # Reject final symlinks and all resolved escapes, even for direct user paths.
    if p.is_symlink():raise ClientError("Symbolic links are not uploaded")
    p=p.resolve(strict=True)
    if not p.is_relative_to(root):raise ClientError("Input outside selected workspace")
    return p

def prepare(root,name,args):
    files=[];dirs=[];total=0;mapping={}
    def pack_file(p,remote):
        nonlocal total
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not stat.S_ISREG(p.stat().st_mode):
            raise ClientError("Only regular files inside the workspace can be uploaded")
        if len(files)+len(dirs)>=MAX_FILES:raise ClientError("Too many files or directories (256 limit)")
        if p.stat().st_size>MAX_INPUT-total:raise ClientError("Combined inputs exceed 8 MiB")
        with p.open("rb") as f:data=f.read(MAX_INPUT-total+1)
        total+=len(data)
        if total>MAX_INPUT:raise ClientError("Combined inputs exceed 8 MiB")
        files.append({"path":remote,"base64":base64.b64encode(data).decode("ascii")})
    def upload(value):
        p=local_path(root,value)
        if p in mapping:return mapping[p]
        remote=f"item{len(mapping)+1}/"+(p.name if p.name else "directory")
        mapping[p]=remote
        if p.is_file():pack_file(p,remote)
        elif p.is_dir():
            dirs.append(remote)
            for folder,subdirs,names in os.walk(p,followlinks=False):
                here=Path(folder)
                subdirs[:]=sorted(x for x in subdirs if x not in SKIP_DIRS and not (here/x).is_symlink())
                for d in subdirs:
                    if len(files)+len(dirs)>=MAX_FILES:raise ClientError("Too many files or directories (256 limit)")
                    dirs.append(remote+"/"+(here/d).relative_to(p).as_posix())
                for n in sorted(names):
                    src=here/n
                    if n in SKIP_FILES or n.startswith(".env.") or src.is_symlink():continue
                    pack_file(src,remote+"/"+src.relative_to(p).as_posix())
        else:raise ClientError("Expected a file or directory")
        return remote
    remote_args=dict(args)
    for k,v in args.items():
        if k in INPUT_KEYS and v:
            remote_args[k]=[upload(x) for x in v] if isinstance(v,list) else upload(v)
    return {"tool":name,"arguments":remote_args,"files":files,"directories":dirs}

def save_results(root,response):
    artifacts=response.get("artifacts",[])
    if not isinstance(artifacts,list) or len(artifacts)>MAX_FILES:raise ClientError("Invalid API artifacts")
    result={"result":response.get("result"),"request_id":response.get("request_id"),"artifacts":[]}
    if not artifacts:return result
    base=root/".toolardo-results"
    if base.is_symlink():raise ClientError("Output location cannot be a symlink")
    base.mkdir(mode=0o700,exist_ok=True)
    if not base.is_dir() or not base.resolve().is_relative_to(root):raise ClientError("Invalid output directory")
    out=Path(tempfile.mkdtemp(prefix="job-",dir=base));total=0;path_map={}
    try:
        for a in artifacts:
            p=a["path"]
            if not isinstance(p,str) or "\\" in p or ":" in p or any(ord(c)<32 for c in p) or any(x in ("",".","..") for x in p.split("/")):
                raise ClientError("Unsafe artifact name")
            if p.split("/")[0] not in ("out",".toolardo-output"):raise ClientError("Unexpected artifact location")
            if not isinstance(a["base64"],str) or len(a["base64"])>((MAX_OUTPUT+2)//3)*4:raise ClientError("Oversized artifact")
            data=base64.b64decode(a["base64"],validate=True);total+=len(data)
            if total>MAX_OUTPUT:raise ClientError("Combined output exceeds 8 MiB")
            dest=out/p
            dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,"wb") as f:f.write(data)
            local=dest.relative_to(root).as_posix();path_map[p]=local
            result["artifacts"].append({"remote_path":p,"path":local,"bytes":len(data)})
    except Exception:
        shutil.rmtree(out)
        raise
    def rewrite(obj):
        if isinstance(obj,str):return path_map.get(obj,obj)
        if isinstance(obj,dict):return {k:rewrite(v) for k,v in obj.items()}
        if isinstance(obj,list):return [rewrite(v) for v in obj]
        return obj
    result["result"]=rewrite(result["result"])
    return result

def parser():
    p=argparse.ArgumentParser(prog="toolardo",description="Toolardo remote API CLI. Key optional during public beta. Requires internet access. Explicit local inputs are uploaded.")
    p.add_argument("--version",action="version",version=__version__)
    p.add_argument("--workspace",default=os.getenv("TOOLARDO_WORKSPACE",os.getcwd()),help="Existing directory for local inputs and outputs")
    sub=p.add_subparsers(dest="group",required=True)
    sub.add_parser("list",help="Live list of enabled remote tools")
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
    a=parser().parse_args(argv)
    try:
        if a.group=="list":res=api("/tools")
        elif a.group=="account":res=api("/account")
        else:
            root=Path(a.workspace).expanduser().resolve(strict=True)
            if not root.is_dir():raise ClientError("Workspace must be a directory")
            t=next(t for t in TOOLS if t["name"]==a.tool)
            args={n:getattr(a,n) for n in t["arguments"] if hasattr(a,n)}
            if not os.getenv("TOOLARDO_API_KEY") and any(args.get(k) for k in INPUT_KEYS):
                account=api("/account")
                if account.get("scope")!="all":
                    raise ClientError("Guest file uploads are disabled. No file sent.")
                if account.get("used_today",0)>=account["daily_limit"] or account.get("server_quota_remaining",0)<1:
                    raise ClientError("Guest quota exhausted. No file sent.")
            res=save_results(root,api("/run",prepare(root,a.tool,args)))
        print(json.dumps(res,ensure_ascii=False,indent=2,allow_nan=False));return 0
    except (ClientError,OSError,ValueError,KeyError) as e:
        print(json.dumps({"error":str(e)[:500]},ensure_ascii=False),file=sys.stderr);return 1
