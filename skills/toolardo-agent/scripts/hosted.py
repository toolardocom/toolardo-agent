#!/usr/bin/env python3
"""Toolardo Hosted Browser pilot client, Python 3.8+ standard library.
User-selected data goes to Toolardo's VPS, only with explicit consent.
No local browser, native executable, additional dependencies or silent fallback.
"""
import argparse,base64,hashlib,json,os,re,secrets,sys,urllib.request,urllib.error
from pathlib import Path
BASE='https://mcp.toolardo.com/api/v2/browser'
MAX_INPUT=16*1024*1024
MAX_RESPONSE=25*1024*1024
class ClientError(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ClientError('HTTP redirect refused')
def emit(v):print(json.dumps(v,ensure_ascii=True,separators=(',',':')),flush=True)
def request(path,method='GET',value=None,*,session_token=None):
    key=os.getenv('TOOLARDO_API_KEY','')
    if key and not re.fullmatch(r'td_[A-Za-z0-9_-]{48}',key):raise ClientError('Invalid Toolardo key format')
    h={'Accept':'application/json','User-Agent':'Toolardo-Hosted/0.3.2a3'}
    if session_token is not None:
        if key or not isinstance(session_token,str) or not re.fullmatch('[a-f0-9]{64}',session_token) or not re.fullmatch(r'/sessions/[a-f0-9]{48}(?:/step)?',path):raise ClientError('Invalid or out-of-scope session token')
        h['Authorization']='ToolardoSession '+session_token
    elif key:h['Authorization']='Bearer '+key
    body=None
    if value is not None:body=json.dumps(value,ensure_ascii=True,separators=(',',':')).encode();h['Content-Type']='application/json'
    req=urllib.request.Request(BASE+path,data=body,headers=h,method=method)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=165) as r:
            raw=r.read(MAX_RESPONSE+1)
            if len(raw)>MAX_RESPONSE:raise ClientError('Response limit exceeded')
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        try:data=json.loads(e.read(4096))
        except Exception:data={}
        code=data.get('error','http_error')
        if not isinstance(code,str) or not re.fullmatch('[a-z0-9_]+',code):code='http_error'
        retry=e.headers.get('Retry-After','')
        if e.code==503 and retry.isdigit():raise ClientError('Service online but busy; retry in '+retry+' seconds ('+code+')')
        raise ClientError('HTTP '+str(e.code)+': '+code) from None
    except (urllib.error.URLError,TimeoutError,OSError):raise ClientError('Hosted endpoint unavailable; no fallback or automatic retry') from None
def selected(workspace,names):
    if len(names)>32:raise ClientError('At most 32 selected files')
    files=[];mapping={};used=set();total=0
    for name in names:
        p=Path(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name or name in mapping:raise ClientError('Use unique workspace-relative file names')
        absolute=workspace/p
        if any(x.is_symlink() for x in [absolute,*[a for a in absolute.parents if workspace in a.parents]]):raise ClientError('Symlinks not allowed')
        if not absolute.is_file() or workspace not in absolute.resolve().parents:raise ClientError('Selected file not found in workspace')
        size=absolute.stat().st_size;total+=size
        if total>MAX_INPUT:raise ClientError('Input limit 16 MiB; guest limit may be lower')
        alias=re.sub(r'[^A-Za-z0-9._ -]','_',p.name)[:100].strip(' .')
        if not alias or not alias[0].isalnum() or alias in used or alias=='toolardo-local-results':alias='file-'+hashlib.sha256(name.encode()).hexdigest()[:16]+re.sub(r'[^A-Za-z0-9.]','',p.suffix)[:15]
        used.add(alias);mapping[name]=alias
        with absolute.open('rb') as f:raw=f.read(size+1)
        if len(raw)!=size:raise ClientError('Input changed during read')
        files.append({'name':alias,'base64':base64.b64encode(raw).decode()})
    return files,mapping
def step(s,sid,aliases,out,session_token=None):
    if type(s)is not dict:raise ClientError('Invalid workflow step')
    s=dict(s)
    if s.get('op')=='upload':
        if not isinstance(s.get('files'),list) or not all(isinstance(x,str) and x in aliases for x in s['files']):raise ClientError('Upload not selected by operator')
        s['files']=[aliases[x] for x in s['files']]
    r=request('/sessions/'+sid+'/step','POST',s,session_token=session_token)
    artifact=r.pop('artifact',None)
    if artifact:
        raw=base64.b64decode(artifact['base64'],validate=True)
        if len(raw)!=artifact['bytes'] or hashlib.sha256(raw).hexdigest()!=artifact['sha256']:raise ClientError('Artifact integrity mismatch')
        name=re.sub(r'[^\w.() -]','_',str(artifact['name']).replace('\\','/').rsplit('/',1)[-1]).strip(' .')[:140] or 'result'
        p=out/name;i=1
        while p.exists():p=out/(Path(name).stem+'-'+str(i)+Path(name).suffix);i+=1
        with p.open('xb') as f:f.write(raw)
        r.update(path=str(p),bytes=len(raw),sha256=artifact['sha256'])
    return r
def reviewed_preset(tool, names, preset):
    if preset != 'pdf-to-excel' or tool != 'pdf-to-excel':
        raise ClientError('Preset does not match the selected tool')
    if not names or any(Path(name).suffix.lower() != '.pdf' for name in names):
        raise ClientError('PDF to Excel preset requires explicitly selected PDF files')
    return [
        {'op':'upload','target':{'selector':'#fileInput'},'files':list(names)},
        {'op':'download','target':{'selector':'#runButton'},'seconds':120},
    ]
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    sub.add_parser('health');sub.add_parser('catalog')
    for mode in ('inspect','run','session'):
        a=sub.add_parser(mode);a.add_argument('tool');a.add_argument('--workspace',required=True,type=Path);a.add_argument('--allow-file',action='append',default=[]);a.add_argument('--consent-hosted',action='store_true',required=True,help='Explicit user consent for remote processing and selected file upload');a.add_argument('--strict-offline-after-input',action='store_true');a.add_argument('--consent-sensitive-hosted',action='store_true',help='Explicit separate consent for sensitive cryptographic/credential tools running remotely')
        if mode=='run':
            choice=a.add_mutually_exclusive_group(required=True)
            choice.add_argument('--workflow',type=Path)
            choice.add_argument('--preset',choices=['pdf-to-excel'],help='Reviewed workflow; uses only explicitly selected PDF files')
    a=p.parse_args()
    try:
        if a.mode in ('health','catalog'):emit(request('/health' if a.mode=='health' else '/tools'));return 0
        ws=a.workspace.resolve(strict=True)
        if not ws.is_dir():raise ClientError('Workspace directory required')
        if a.mode=='inspect' and a.allow_file:raise ClientError('Inspect does not take files')
        workflow=None
        if a.mode=='run':
            workflow=reviewed_preset(a.tool,a.allow_file,a.preset) if a.preset else json.loads(a.workflow.read_text())
            if type(workflow)is not list or len(workflow)>100:raise ClientError('Workflow must be list of up to 100 steps')
        files,aliases=selected(ws,a.allow_file)
        root=ws/'toolardo-hosted-results'
        if root.is_symlink():raise ClientError('Output directory must not be symlink')
        root.mkdir(mode=0o700,exist_ok=True);out=root/secrets.token_hex(10);out.mkdir(mode=0o700)
        guest=not bool(os.getenv('TOOLARDO_API_KEY',''))
        started=request('/sessions','POST',{'tool':a.tool,'files':files,'consent':True,'strict':a.strict_offline_after_input,'max_credits':0,**({'consent_sensitive':True} if a.consent_sensitive_hosted else {}),**({'session_auth':'token-v1'} if guest else {})})
        del files
        sid=started.pop('session_id')
        session_token=started.pop('session_token',None)
        if guest and (not isinstance(session_token,str) or not re.fullmatch('[a-f0-9]{64}',session_token)):raise ClientError('Guest session token missing or invalid; no IP fallback')
        if not guest and session_token is not None:raise ClientError('Unexpected guest session token')
        if not re.fullmatch('[a-f0-9]{48}',sid):raise ClientError('Invalid session response')
        emit(started)
        try:
            if a.mode=='inspect':emit(step({'op':'snapshot'},sid,aliases,out,session_token))
            elif a.mode=='run':
                for i,s in enumerate(workflow):emit({'step':i,'result':step(s,sid,aliases,out,session_token)})
            else:
                for line in sys.stdin:
                    s=json.loads(line)
                    if s=={'op':'close'}:break
                    emit(step(s,sid,aliases,out,session_token))
            emit({'status':'workflow_finished_not_content_certification','output_directory':str(out)})
        finally:
            try:request('/sessions/'+sid,'DELETE',session_token=session_token)
            except ClientError:emit({'warning':'Session closure not confirmed; server idle expiry applies'})
        return 0
    except (ClientError,ValueError,OSError,KeyError,TypeError) as e:
        emit({'error':str(e) if isinstance(e,ClientError) else 'invalid_input_or_response'});return 1
if __name__=='__main__':sys.exit(main())
