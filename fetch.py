"""抓取 Threads 當日熱門貼文，輸出 data/YYYY-MM-DD.json 與 data/latest.json。

需要環境變數 THREADS_TOKEN（Threads API 長效存取權杖，須有 threads_keyword_search 權限）。
關鍵字清單在 keywords.txt，一行一個。
"""
import json, os, sys, time, datetime, urllib.parse, urllib.request
from pathlib import Path

API = "https://graph.threads.net/v1.0/keyword_search"
FIELDS = "id,text,media_type,permalink,timestamp,username,media_url,thumbnail_url"
TZ = datetime.timezone(datetime.timedelta(hours=8))
ROOT = Path(__file__).parent

def search(token, q, since):
    params = {"q": q, "search_type": "TOP", "fields": FIELDS,
              "since": since, "limit": 50, "access_token": token}
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r).get("data", [])

def main():
    token = os.environ.get("THREADS_TOKEN")
    if not token:
        sys.exit("缺少 THREADS_TOKEN")
    keywords = [k.strip() for k in (ROOT / "keywords.txt").read_text("utf-8").splitlines() if k.strip()]
    since = int(time.time()) - 86400
    posts = {}
    for kw in keywords:
        try:
            results = search(token, kw, since)
        except Exception as e:
            print(f"[{kw}] 失敗：{e}", file=sys.stderr)
            continue
        for rank, p in enumerate(results):
            score = 50 - rank  # TOP 排序越前面分數越高；多個關鍵字命中會累加
            e = posts.setdefault(p["id"], {**p, "keywords": [], "score": 0})
            e["keywords"].append(kw)
            e["score"] += score
    items = sorted(posts.values(), key=lambda p: p["score"], reverse=True)[:100]
    if not items:
        print("沒有搜到任何貼文（應用程式可能還在測試模式），保留現有資料")
        return
    today = datetime.datetime.now(TZ).strftime("%Y-%m-%d")
    out = {"date": today, "generated_at": datetime.datetime.now(TZ).isoformat(), "posts": items}
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    for name in (f"{today}.json", "latest.json"):
        (data / name).write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    dates = sorted({p.stem for p in data.glob("20*.json")}, reverse=True)
    (data / "index.json").write_text(json.dumps(dates, ensure_ascii=False), "utf-8")
    print(f"{today}: {len(items)} 篇")

if __name__ == "__main__":
    main()
