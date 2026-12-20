import urllib.request
import re
import json
import os
import html

CACHE_FILE = "cache_passmark.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}

def fetch_chart(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw_html = resp.read().decode("utf-8", errors="ignore")
    
    results = {}
    items = re.findall(r'<li id="rk\d+".*?</li>', raw_html, re.S)
    for item in items:
        name_m = re.search(r'class="prdname"[^>]*>(.*?)<', item, re.S)
        score_m = re.search(r'class="count"[^>]*>([\d,]+)<', item, re.S)
        if name_m and score_m:
            name = html.unescape(name_m.group(1)).strip()
            score = int(score_m.group(1).replace(",", ""))
            if name and score > 0:
                results[name] = score
    return results

def main():
    old_data = {"cpu": {}, "gpu": {}}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            pass

    new_data = {"cpu": dict(old_data.get("cpu", {})), "gpu": dict(old_data.get("gpu", {}))}
    updated = False

    try:
        cpu_scores = fetch_chart("https://cpubenchmark.net")
        if not cpu_scores:
            cpu_scores = fetch_chart("https://cpubenchmark.net")
        if len(cpu_scores) > 50:
            new_data["cpu"].update(cpu_scores)
            updated = True
            print(f"CPU PassMark 抓取成功: {len(cpu_scores)} 筆")
    except Exception as e:
        print(f"CPU PassMark 抓取異常，保留舊快取: {e}")

    try:
        gpu_scores = fetch_chart("https://videocardbenchmark.net")
        if not gpu_scores:
            gpu_scores = fetch_chart("https://videocardbenchmark.net")
        if len(gpu_scores) > 50:
            new_data["gpu"].update(gpu_scores)
            updated = True
            print(f"GPU PassMark 抓取成功: {len(gpu_scores)} 筆")
    except Exception as e:
        print(f"GPU PassMark 抓取異常，保留舊快取: {e}")

    if updated or not os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(new_data, f, ensure_ascii=False, indent=2)
        print("cache_passmark.json 已更新。")

if __name__ == "__main__":
    main()
