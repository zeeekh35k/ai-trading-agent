import sys, re, urllib.request, html
def fetch(u):
    rq=urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"})
    return urllib.request.urlopen(rq, timeout=20).read().decode("utf-8","ignore")
def to_md(t):
    t=re.sub(r"<script.*?</script>|<style.*?</style>","",t,flags=re.S)
    t=re.sub(r"<h1[^>]*>(.*?)</h1>",r"# \1\n",t,flags=re.S); t=re.sub(r"<h2[^>]*>(.*?)</h2>",r"## \1\n",t,flags=re.S)
    t=re.sub(r"<a[^>]+href=\"([^\"]+)\"[^>]*>(.*?)</a>",r"[\2](\1)",t,flags=re.S)
    t=re.sub(r"<[^>]+>"," ",t); t=html.unescape(t)
    return re.sub(r"\n\s*\n+","\n",re.sub(r"[ \t]+"," ",t)).strip()
def main():
    a=sys.argv[1:]
    if len(a)<2: print("usage: python -m moli <url>"); return
    u=a[-1]
    try:
        md=to_md(fetch(u))
        if "--json" in a: print(__import__("json").dumps({"url":u,"chars":len(md),"headings":re.findall(r"^#+ .*",md,re.M)[:20]},ensure_ascii=False))
        else: print(md[:4000])
    except Exception as e: print("fetch failed:", e)
