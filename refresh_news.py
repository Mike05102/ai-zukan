import concurrent.futures
import datetime as dt
import json
import pathlib
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

SOURCES = {
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google AI": "https://blog.google/technology/ai/rss/",
    "Hugging Face": "https://huggingface.co/blog/feed.xml",
    "GitHub Changelog": "https://github.blog/changelog/feed/",
}
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "public" / "news.json"
def collect(pair):
    name, url = pair
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"AI-Zukan/1.0 RSS reader"})
        with urllib.request.urlopen(req, timeout=8) as res:
            raw = res.read(2_000_001)
        if len(raw)>2_000_000 or b"<!DOCTYPE" in raw.upper(): raise ValueError("feed size or DTD")
        root = ET.fromstring(raw)
        items=[]
        for item in root.findall("./channel/item")[:15]:
            title=(item.findtext("title") or "").strip()
            link=(item.findtext("link") or "").strip()
            date=(item.findtext("pubDate") or "").strip()
            if not title or urllib.parse.urlparse(link).scheme!="https": continue
            try: stamp=parsedate_to_datetime(date).astimezone(dt.timezone.utc).isoformat()
            except (ValueError,TypeError,OverflowError): stamp=""
            items.append({"source":name,"title":title[:500],"url":link,"date":stamp})
        return name,items,None
    except Exception as e:
        return name,[],type(e).__name__
def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(collect,SOURCES.items()))
    items={x["url"]:x for _,rows,_ in results for x in rows}
    data={"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"items":sorted(items.values(),key=lambda x:x["date"],reverse=True)[:50],"sources":{n:{"count":len(rows),"error":err} for n,rows,err in results},"error":all(err is not None for _,_,err in results)}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(data["sources"]))
if __name__=="__main__": main()
