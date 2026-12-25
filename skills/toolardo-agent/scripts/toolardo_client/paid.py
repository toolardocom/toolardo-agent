"""Thin paid CLI transport. No private engines, models, or execution code."""
from __future__ import annotations
import argparse,base64,json,os,re,shutil,stat,sys,tempfile,uuid
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler
from urllib.error import HTTPError,URLError
from urllib.parse import urlsplit,quote
DEFAULT="https://mcp.toolardo.com/api/v2"
MAX_INPUT=16*1024*1024;MAX_OUTPUT=24*1024*1024;MAX_FILES=256
class ClientError(Exception):pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def emit(x):print(json.dumps(x,ensure_ascii=True,separators=(",",":"),allow_nan=False))
def api(path,body=None,requires_key=True):
    url=DEFAULT
    # No arbitrary HTTPS alternate destination. Explicit loopback testing only.
    override=os.getenv("TOOLARDO_V2_TEST_URL")
    if override:
        p=urlsplit(override)
        if os.getenv("TOOLARDO_V2_LOOPBACK_TEST")!="1" or p.scheme!="http" or p.hostname!="127.0.0.1" or p.path!="/api/v2" or p.username or p.password or p.query or p.fragment:
            raise ClientError("Invalid loopback test endpoint")
        url=override
    key=os.getenv("TOOLARDO_API_KEY","")
    if requires_key and key and not re.fullmatch(r"td_[A-Za-z0-9_-]{48}",key):raise ClientError("Invalid Toolardo API key")
    data=json.dumps(body,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode() if body is not None else None
    if data and len(data)>23*1024*1024:raise ClientError("Request exceeds upload limit")
    h={"Accept":"application/json","Content-Type":"application/json","User-Agent":"Toolardo-CLI/0.2.0rc2"}
    if requires_key and key:h["Authorization"]="Bearer "+key
    # Test fixture may set expected host; production always uses URL host.
    if override:
        h["Host"]="mcp.toolardo.com"
        h["X-Real-IP"]="198.51.100.7"
    req=Request(url+path,data=data,headers=h)
    opener=build_opener(ProxyHandler({}),NoRedirect())
    def decode(r):
        raw=r.read(35*1024*1024+1)
        if len(raw)>35*1024*1024:raise ClientError("Response too large")
        return json.loads(raw)
    try:
        with opener.open(req,timeout=220) as r:return decode(r)
    except HTTPError as e:
        try:
            code=decode(e).get("error")
            if not isinstance(code,str) or not re.fullmatch(r"[a-z_]{1,60}",code):code="request_failed"
        except Exception:code="request_failed"
        raise ClientError(f"HTTP {e.code}: {code}") from None
    except (URLError,TimeoutError):raise ClientError("Connection failed; check request status before retrying") from None
def relative_name(s):
    if not isinstance(s,str) or not s or len(s)>400 or re.search(r"[\\:\x00-\x1f\x7f]",s):
        raise ClientError("Use a plain workspace-relative path")
    parts=s.split("/")
    chain=len(parts)>=4 and parts[0]=="toolardo-paid-results" and parts[1].startswith("job-") and parts[2]==".toolardo-output"
    if any(not p or p in (".","..") or (p.startswith(".") and not (chain and i==2)) or len(p)>150 for i,p in enumerate(parts)):
        raise ClientError("Use a plain workspace-relative path")
    return s
def safe_local(root,name):
    relative_name(name)
    p=root/name
    # reject symlinks at every ancestor, special files, and paths outside workspace
    if any((root.joinpath(*Path(name).parts[:i])).is_symlink() for i in range(1,len(Path(name).parts)+1)):
        raise ClientError("Symbolic links are not uploaded")
    p=p.resolve(strict=True)
    if not p.is_relative_to(root) or not stat.S_ISREG(p.stat().st_mode):raise ClientError("Upload must be a regular workspace file")
    if p.name.lower() in {"credentials","credentials.json","secrets.json","id_rsa","id_ed25519"} or p.suffix.lower() in {".pem",".key",".p12",".pfx",".kdbx",".keystore"}:
        raise ClientError("Credential or private-key files cannot be uploaded")
    return p
def package(root,names):
    if len(names)>MAX_FILES or len(names)!=len(set(names)):raise ClientError("Too many or duplicate upload paths")
    items=[];n=0
    for name in names:
        p=safe_local(root,name)
        if p.stat().st_size>MAX_INPUT-n:raise ClientError("Combined input exceeds 16 MiB")
        with p.open("rb") as f:b=f.read(MAX_INPUT-n+1)
        n+=len(b)
        if n>MAX_INPUT:raise ClientError("Combined input exceeds 16 MiB")
        items.append({"path":name,"base64":base64.b64encode(b).decode()})
    return items
def save_results(root,r):
    if not isinstance(r,dict) or r.get("status")!="ok" or not isinstance(r.get("artifacts"),list) or not 1<=len(r["artifacts"])<=MAX_FILES:
        raise ClientError("Invalid response")
    base=root/"toolardo-paid-results"
    if base.is_symlink():raise ClientError("Unsafe result directory")
    base.mkdir(mode=0o700,exist_ok=True)
    if not base.resolve().is_relative_to(root) or not base.is_dir():raise ClientError("Unsafe result directory")
    job=Path(tempfile.mkdtemp(prefix="job-",dir=base));total=0;paths=[]
    try:
        for a in r["artifacts"]:
            p=a["path"];enc=a["base64"]
            if type(p)is not str or len(p)>500 or re.search(r"[\\:\x00-\x1f\x7f]",p) or any(x in ("",".","..") for x in p.split("/")):
                raise ClientError("Unsafe artifact name")
            if p!="receipt.json" and p.split("/")[0] not in {"out",".toolardo-output"}:raise ClientError("Unexpected artifact location")
            if not isinstance(enc,str) or len(enc)>((MAX_OUTPUT+2)//3)*4:raise ClientError("Output too large")
            data=base64.b64decode(enc,validate=True);total+=len(data)
            if total>MAX_OUTPUT:raise ClientError("Output too large")
            dest=job/p;dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"wb") as f:f.write(data)
            paths.append(dest.relative_to(root).as_posix())
        if not (job/"receipt.json").is_file():raise ClientError("Missing receipt")
        return {"status":"ok","request_id":r["request_id"],"charged_credits":r["charged_credits"],
                "result_dir":job.relative_to(root).as_posix(),"receipt":(job/"receipt.json").relative_to(root).as_posix(),
                "artifact_count":len(paths),"bytes":total}
    except Exception:
        shutil.rmtree(job);raise
def main(argv=None):
    p=argparse.ArgumentParser(prog="toolardo paid",description="Hosted paid tools. Only explicitly selected files are transmitted.")
    p.add_argument("--workspace",default=os.getcwd());subs=p.add_subparsers(dest="cmd",required=True)
    l=subs.add_parser("list");l.add_argument("--query",default="");l.add_argument("--limit",type=int,default=12)
    d=subs.add_parser("describe");d.add_argument("tool")
    subs.add_parser("account")
    q=subs.add_parser("status");q.add_argument("request_id")
    e=subs.add_parser("run");e.add_argument("tool");g=e.add_mutually_exclusive_group();g.add_argument("--args",default="{}");g.add_argument("--args-file")
    e.add_argument("--file",action="append",default=[],help="Explicit workspace-relative file, repeatable")
    e.add_argument("--allow-remote",action="store_true",required=True,help="Authorize transmitting selected data to Toolardo")
    e.add_argument("--max-credits",type=int,required=True,help="Maximum charge authorized for this single job")
    e.add_argument("--request-id",default="")
    a=p.parse_args(argv);rid=None
    try:
        if a.cmd=="account":r=api("/account")
        elif a.cmd=="status":
            if not re.fullmatch("[a-f0-9]{32}",a.request_id):raise ClientError("Invalid request ID")
            r=api("/requests/"+a.request_id)
        elif a.cmd in ("list","describe"):
            if a.cmd=="describe":
                if not re.fullmatch(r"[a-z0-9-]{1,100}",a.tool):raise ClientError("Invalid tool name")
                r=api("/tools/"+a.tool,requires_key=False)
            else:
                ts=api("/tools",requires_key=False)["tools"]
                matches=[{"name":x["name"],"cost_credits":x["cost_credits"]} for x in ts if a.query.lower() in (x["name"]+" "+x["title"]).lower()]
                r={"total":len(matches),"tools":matches[:max(0,min(a.limit,100))]}
        else:
            root=Path(a.workspace).resolve(strict=True)
            if not root.is_dir():raise ClientError("Workspace must be a directory")
            if not 0<=a.max_credits<=10000:raise ClientError("Invalid maximum credit charge")
            rid=a.request_id or uuid.uuid4().hex
            if not re.fullmatch("[a-f0-9]{32}",rid):raise ClientError("Invalid request ID")
            spec=next((x for x in api("/tools",requires_key=False)["tools"] if x["name"]==a.tool),None)
            if spec is None:raise ClientError("Tool not enabled")
            acc=api("/account")
            cost=spec["cost_credits"] if acc.get("charge_required",True) else 0
            if cost>a.max_credits:raise ClientError("Tool price exceeds authorized credits; no data sent")
            if acc["credits"]<cost or acc["used_today"]>=acc["daily_limit"] or acc.get("server_quota_remaining",1)<1:raise ClientError("Insufficient credits or quota; no data sent")
            if acc.get("plan")=="guest" and a.file and acc.get("guest_scope")=="text":raise ClientError("Anonymous file uploads disabled; no data sent")
            if acc.get("plan")=="guest" and len(a.file)>32:raise ClientError("Anonymous file limit exceeded; no data sent")
            args=json.loads(safe_local(root,a.args_file).read_text() if a.args_file else a.args)
            if type(args)is not dict:raise ClientError("Arguments must be JSON object")
            # args/spec content and every selected file are sent only after --allow-remote.
            files=package(root,a.file)
            if acc.get("plan")=="guest" and sum(len(x["base64"]) for x in files)>((2*1024*1024+2)//3)*4:raise ClientError("Anonymous input exceeds 2 MiB; no data sent")
            payload={"tool":a.tool,"arguments":args,"files":files,"request_id":rid,"max_credits":a.max_credits}
            r=save_results(root,api("/run",payload))
        emit(r);return 0
    except (ClientError,OSError,ValueError,KeyError,TypeError,RecursionError) as ex:
        e={"error":str(ex) if isinstance(ex,ClientError) else "Invalid local input or server response"}
        if rid:e["request_id"]=rid
        print(json.dumps(e,separators=(",",":")),file=sys.stderr);return 1
if __name__=="__main__":raise SystemExit(main())
