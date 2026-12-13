import json
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# ================= 配置区 =================
# 监控的公开通知页面（后续可按需追加学院官网的通知栏网址）
URLS = {
    "教务处-教学通知": "https://jwc.gzhu.edu.cn/jxtz.htm",
    "学校-通知公告": "https://www.gzhu.edu.cn/z__l/tzgg.htm",
}

# 推送方式（在 GitHub Secrets 中配置，不要直接写在这里）
BARK_URL = os.getenv("BARK_URL", "")
PUSHPLUS_TOKEN = os.getenv("PUSHPLUS_TOKEN", "")

SEEN_FILE = "seen.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
# ==========================================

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
    if not new_items:
        return

    title = f"广大新通知 ({len(new_items)}条)"
    lines = [f"【{item['source']}】{item['title']}\n{item['url']}" for item in new_items]
    content = "\n\n".join(lines)

    # 1. Bark 推送 (iPhone)
    if BARK_URL:
        url = BARK_URL.rstrip("/") + f"/{requests.utils.quote(title)}/{requests.utils.quote(content)}"
        requests.get(url, timeout=10)

    #
