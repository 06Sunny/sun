import json
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URLS = {
    "教务处-教学通知": "https://jwc.gzhu.edu.cn/jxtz.htm",
    "学校-通知公告": "https://www.gzhu.edu.cn/z__l/tzgg.htm",
    "机电学院-通知公告": "https://jdxy.gzhu.edu.cn/tzgg.htm",   # 待核对：若抓取不到，替换为机电学院通知栏实际网址
    "创业学院-通知公告": "https://cxcy.gzhu.edu.cn/tzgg.htm",  # 待核对：若抓取不到，替换为创业学院通知栏实际网址
}

BARK_URL = os.getenv("BARK_URL", "")
SEEN_FILE = "seen.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_seen(seen_set):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen_set), f, ensure_ascii=False, indent=2)

def fetch_notices(name, url):
    notices = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.encoding = resp.apparent_encoding
        soup = BeautifulSoup(resp.text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            title = a.get_text(strip=True)
            if "info/" in href and len(title) > 5:
                full_url = urljoin(url, href)
                notices.append({"source": name, "title": title, "url": full_url})
    except Exception as e:
        print(f"[错误] 抓取 {name} 失败: {e}")
    return notices

def send_notification(new_items):
    if not new_items or not BARK_URL:
        return
    title = f"广大新通知 ({len(new_items)}条)"
    lines = [f"【{item['source']}】{item['title']}\n{item['url']}" for item in new_items]
    content = "\n\n".join(lines)
    url = BARK_URL.rstrip("/") + f"/{requests.utils.quote(title)}/{requests.utils.quote(content)}"
    requests.get(url, timeout=10)

def main():
    seen = load_seen()
    is_first_run = len(seen) == 0
    new_items = []

    for name, url in URLS.items():
        items = fetch_notices(name, url)
        for item in items:
            if item["url"] not in seen:
                seen.add(item["url"])
                new_items.append(item)

    if new_items:
        save_seen(seen)
        if not is_first_run:
            send_notification(new_items)
            print(f"已推送 {len(new_items)} 条新通知。")
        else:
            print(f"首次运行，已初始化记录 {len(new_items)} 条历史通知。")
    else:
        print("暂无新通知。")

if __name__ == "__main__":
    main()
