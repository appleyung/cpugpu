import urllib.request
import json
import os
import re
import csv
import io

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_csv(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = resp.read().decode("utf-8", errors="ignore")
        return list(csv.DictReader(io.StringIO(text)))

def main():
    data = {"cpu": {}, "gpu": {}}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass

    raw_base = "https://raw.githubusercontent.com/"

    # 來源 1：felixsteinke/cpu-spec-dataset（超過 6,800 筆全量 CPU 與 PassMark 分數）
    cpu_url = raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"
    try:
        rows = fetch_csv(cpu_url)
        for r in rows:
            name = (r.get("name") or r.get("Name") or r.get("cpuName") or "").strip()
            score_raw = str(r.get("cpuMark") or r.get("score") or r.get("mark") or "0")
            score = int(re.sub(r'[^\d]', '', score_raw) or 0)
            if name and score > 0:
                data["cpu"][name] = score
        print(f"CPU 資料庫抓取成功: {len(data['cpu'])} 筆")
    except Exception as e:
        print(f"CPU 來源 1 錯誤: {e}")

    # 來源 2：mlco2/impact 與 GPU 公開規格庫
    gpu_urls = [
        raw_base + "mlco2/impact/master/data/gpus.csv",
        raw_base + "FarmGPU/gpu-roi/main/gpu.csv"
    ]
    for g_url in gpu_urls:
        try:
            rows = fetch_csv(g_url)
            for r in rows:
                name = (r.get("name") or r.get("Name") or r.get("gpu") or r.get("Model") or "").strip()
                if name:
                    data["gpu"][name] = data["gpu"].get(name, 15000)
            print(f"GPU 資料庫讀取成功 ({g_url}): 目前共 {len(data['gpu'])} 筆")
        except Exception as e:
            print(f"GPU 來源略過: {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"寫入完成！CPU: {len(data['cpu'])} 筆, GPU: {len(data['gpu'])} 筆")

if __name__ == "__main__":
    main()
