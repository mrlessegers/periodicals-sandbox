import json, urllib.request, urllib.parse, sys, csv, re
H={"User-Agent":"UPFI-periodical-index-drafts/1.0"}
def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=60) as r:
        b=r.read()
    return b if raw else json.loads(b)
def search(q,fl,rows=500):
    u="https://archive.org/advancedsearch.php?"+urllib.parse.urlencode({"q":q,"fl[]":fl,"rows":rows,"output":"json"},doseq=True)
    return get(u)["response"]
iss=list(csv.DictReader(open('sheets/issues.csv',encoding='utf-8-sig')))
arts=list(csv.DictReader(open('sheets/articles.csv',encoding='utf-8-sig')))
has={a['issue_id'] for a in arts}
from collections import Counter
empty=Counter(i['periodical_name'] for i in iss if i['objectid'] not in has)
for mag,n in empty.most_common():
    t=re.split(r'\s*:\s*',mag)[0].replace('"','')
    try:
        d=search(f'collection:(sim_microfilm) AND title:("{t}")',["identifier","title","date","collection"],rows=5)
        pubs=Counter(c for x in d["docs"] for c in (x.get("collection") or []) if str(c).startswith("pub_"))
        print("SIM|",mag,"|",n,"|",d["numFound"],"|",dict(pubs),"|",[x.get("title") for x in d["docs"][:2]])
    except Exception as e:
        print("SIM|",mag,"|ERR",e)
for ident in sys.argv[1:]:
    try:
        m=get("https://archive.org/metadata/"+ident)
        md=m.get("metadata",{})
        print("@@",ident,{k:md.get(k) for k in ("title","volume","issue","date","access-restricted-item","collection")})
        files=[f["name"] for f in m.get("files",[])]
        print("@@ files",[f for f in files if f.endswith(("_djvu.txt",".pdf","_page_numbers.json","_hocr.html","_chocr.html.gz"))][:10])
        t=[f for f in files if f.endswith("_djvu.txt")]
        if t:
            try:
                txt=get("https://archive.org/download/"+ident+"/"+urllib.parse.quote(t[0]),raw=True).decode("utf-8","replace")
                print("@@ TEXT OK",len(txt)); print(txt[:6000])
            except Exception as e: print("@@ TEXT ERR",e)
    except Exception as e:
        print("@@",ident,"ERR",e)
