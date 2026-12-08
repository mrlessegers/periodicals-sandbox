import urllib.request, re, html, sys
H={"User-Agent":"Mozilla/5.0 (UPFI-periodical-index-drafts/1.0)"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60) as r:
            return r.status, r.geturl(), r.read().decode("utf-8","replace")
    except Exception as e:
        return str(e), u, ""
for u in sys.argv[1:]:
    st,final,b=get(u)
    t=re.sub(r"<script.*?</script>|<style.*?</style>","",b,flags=re.S)
    links=sorted(set(re.findall(r'href="([^"]+)"',b)))
    txt=html.unescape(re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",t)))
    print("=====",u,st,final,len(b))
    print(txt[:3000])
    print("LINKS:",[l for l in links if re.search(r"issue|article|interview|/\d{4}/|fall|winter|spring|summer",l)][:80])
