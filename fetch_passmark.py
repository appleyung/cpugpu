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

def get_col(row, keywords):
    for k, v in row.items():
        if not k or v is None:
            continue
        clean_k = k.lower().replace(" ", "").replace("_", "")
        if any(kw in clean_k for kw in keywords):
            return str(v).strip()
    return ""

def main():
    data = {"cpu": {}, "gpu": {}}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass

            raw_base = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))


    # 來源 1：全量 CPU 跑分與規格庫（自動適應所有欄位名稱）
    cpu_urls = [
        raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv",
        raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv",
        raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv"
    ]
    for c_url in cpu_urls:
        try:
            rows = fetch_csv(c_url)
            for r in rows:
                name = get_col(r, ["cpuname", "name", "model"])
                score_raw = get_col(r, ["cpumark", "passmark", "mark", "score"])
                score = int(re.sub(r'[^\d]', '', score_raw) or 0)
                if name:
                    if score > 0:
                        data["cpu"][name] = score
                    elif name not in data["cpu"]:
                        data["cpu"][name] = 10000
            print(f"CPU 來源讀取成功 ({c_url.split('/')[-1]}): 目前共 {len(data['cpu'])} 筆")
        except Exception as e:
            print(f"CPU 來源略過: {e}")

    # 來源 2：全量 GPU 資料庫
    gpu_urls = [
        raw_base + "mlco2/impact/master/data/gpus.csv"
    ]
    for g_url in gpu_urls:
        try:
            rows = fetch_csv(g_url)
            for r in rows:
                name = get_col(r, ["name", "gpu", "model"])
                if name:
                    data["gpu"][name] = data["gpu"].get(name, 15000)
            print(f"GPU 來源讀取成功: 目前共 {len(data['gpu'])} 筆")
        except Exception as e:
            print(f"GPU 來源略過: {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"最終總計: CPU {len(data['cpu'])} 筆, GPU {len(data['gpu'])} 筆")

if __name__ == "__main__":
    main()
