"""Compact, model-independent discovery; no uploads or authorization headers."""
import argparse, re, json, difflib
from toolardo_client.paid import api, ClientError
# These are discovery hints, not operation equivalence or claims.
ALIASES={
 "regex-tester":"regular expression regexp regex pattern match substitution capture group replace metacharacter",
 "grep-text-filter":"grep regex search filter lines text pattern matching find matching rows",
 "awk-text-analyzer":"awk regex text filter columns fields delimiters aggregate records line processing",
 "remove-duplicate-lines":"deduplicate dedup unique repeated lines distinct text",
 "remove-duplicates-excel":"deduplicate dedup unique repeated rows records spreadsheet xlsx",
 "duplicate-file-finder":"deduplicate duplicate identical files same hash",
 "pdf-to-excel":"invoice bill digital pdf table spreadsheet xlsx extract convert tabular",
 "pdf-to-word":"digital pdf editable docx document table convert",
 "ocr-pdf":"scanned scan image pdf optical character recognition searchable",
 "ocr-to-text":"scanned scan image pdf optical character recognition extract text",
 "ocr2pdf-rapid":"scanned scan image pdf optical character recognition searchable",
 "compress-pdf":"shrink reduce size optimize compression smaller pdf",
 "split-pdf":"separate divide chunk pages pdf",
 "merge-pdf":"combine join concatenate append pdf",
 "csv-to-excel":"csv comma separated spreadsheet xlsx convert",
 "excel-to-csv":"spreadsheet xlsx comma separated csv convert",
 "smiles-to-mol2":"smiles molecule chemical chemistry ligand structure mol2 conversion",
 "smiles-to-sdf":"smiles molecule chemical chemistry ligand structure sdf conversion",
 "string-escape":"escape unescape quotation backslash newline special characters",
}
STOP=set("a an the with for of from and or in my to into please use convert tool file files do how can using".split())
def terms(s):
    return re.findall(r"[a-z0-9]+",s.lower())
def rank(query, tools, limit=8):
    raw=terms(query); q=[x for x in raw if x not in STOP] or raw
    phrase=" ".join(raw); direction=re.search(r"\b([a-z0-9]+) to ([a-z0-9]+)\b",phrase)
    if not q:return []
    candidates=[]
    for t in tools:
        name=t.get("name",""); title=t.get("title",""); cat=t.get("category","")
        if not name:continue
        n=set(terms(name+" "+title)); a=set(terms(ALIASES.get(name,""))); c=set(terms(cat))
        score=0.;matched=[]
        for w in set(q):
            if w in n: score+=5;matched.append(w)
            elif w in a: score+=2.5;matched.append(w)
            elif w in c: score+=.8;matched.append(w)
            elif len(w)>=5:
                near=difflib.get_close_matches(w,n,n=1,cutoff=.83)
                if near:score+=1.0;matched.append(w+"~"+near[0])
        if not matched:continue
        if name=="-".join(raw) or name=="-".join(q):score+=15
        if direction:
            src,dst=direction.groups(); label=" ".join(terms(name))
            if f"{src} to {dst}" in label:score+=12
            elif f"{dst} to {src}" in label:score*=.15
        phrase=" ".join(q)
        if len(q)>1 and phrase in " ".join(terms(title)):score+=3
        # More query coverage wins; penalize generic one-word hits.
        score*=.5+.5*len(matched)/len(set(q))
        candidates.append((score,name,{"name":name,"title":title,"category":cat,"cost_credits":t.get("cost_credits"),"matched":sorted(matched),"score":round(score,2)}))
    if not candidates:return []
    best=max(s for s,_,_ in candidates)
    return [row for _,_,row in sorted((x for x in candidates if x[0]>=max(1.,best*.25)),key=lambda x:(-x[0],x[1]))[:max(1,min(limit,12))]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("query");p.add_argument("--limit",type=int,default=8);a=p.parse_args()
    try:
        catalog=api("/tools",requires_key=False)
        rows=rank(a.query,catalog["tools"],a.limit)
        print(json.dumps({"query":a.query,"suggestions":rows,"note":"Ranked suggestions only. Confirm exact tool functionality and schema with paid describe; refine the query if needed."},ensure_ascii=True,separators=(",",":")))
    except (ClientError,ValueError,KeyError,TypeError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,ClientError) else "Invalid catalog response"}))
        return 1
    return 0
if __name__=="__main__":raise SystemExit(main())
