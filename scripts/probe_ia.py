import json, urllib.request, urllib.parse, sys
H={"User-Agent":"UPFI-periodical-index-drafts/1.0"}
def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=60) as r:
        b=r.read()
    return b if raw else json.loads(b)
QS={
 "Fangoria":'title:(fangoria) AND mediatype:texts',
 "AmCin":'title:("american cinematographer") AND mediatype:texts',
 "AmFilm":'title:("american film") AND mediatype:texts AND date:[1975-01-01 TO 1992-12-31]',
 "Filmfax":'title:(filmfax) AND mediatype:texts',
 "Starlog":'title:(starlog) AND mediatype:texts',
 "FilmThreat":'title:("film threat") AND mediatype:texts',
 "Super8":'title:("super 8 filmmaker" OR "super-8 filmmaker" OR "super 8 filmaker") AND mediatype:texts',
 "Bomb":'title:("bomb magazine" OR "bomb no") AND mediatype:texts',
 "MovieMaker":'title:("moviemaker" OR "movie maker magazine") AND mediatype:texts',
 "HKFA":'title:("hong kong film archive newsletter") AND mediatype:texts',
}
for k,q in QS.items():
    u="https://archive.org/advancedsearch.php?"+urllib.parse.urlencode({"q":q,"fl[]":["identifier","title","date","collection","volume","issue"],"rows":400,"output":"json"},doseq=True)
    try:
        d=get(u)["response"]
    except Exception as e:
        print("##",k,"ERR",e); continue
    print("##",k,d["numFound"])
    for x in d["docs"][:400]:
        print("  ",x.get("identifier"),"|",str(x.get("title"))[:80],"|",str(x.get("date"))[:10],"|",str(x.get("collection"))[:60])
# sample OCR of one item
for ident in sys.argv[1:]:
    try:
        m=get("https://archive.org/metadata/"+ident)
        files=[f["name"] for f in m.get("files",[])]
        print("@@",ident,[f for f in files if f.endswith(("_djvu.txt",".pdf","_hocr.html","_page_numbers.json"))][:10])
        t=[f for f in files if f.endswith("_djvu.txt")]
        if t:
            txt=get("https://archive.org/download/"+ident+"/"+urllib.parse.quote(t[0]),raw=True).decode("utf-8","replace")
            print(txt[:7000])
    except Exception as e:
        print("@@",ident,"ERR",e)
