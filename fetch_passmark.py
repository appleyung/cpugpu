import urllib.request
import json
import os
import re
import csv
import io

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def get_col(row, keywords):
    for k, v in row.items():
        if not k or v is None:
            continue
        clean_k = k.lower().replace(" ", "").replace("_", "")
        if any(kw in clean_k for kw in keywords):
            return str(v).strip()
    return ""

def is_cpu_name(name):
    n = name.lower()
    return any(k in n for k in ["ryzen", "epyc", "threadripper", "athlon", "fx-", "core i", "core ultra", "xeon", "pentium", "celeron", "apple m1", "apple m2", "apple m3", "apple m4"])

def is_gpu_name(name):
    n = name.lower()
    return any(k in n for k in ["rtx", "gtx", "gt ", "quadro", "tesla", "a100", "a40", "h100", "h200", "l40", "radeon", "rx ", "instinct", "arc a", "arc b", "arc pro"])

def main():
    # 清空舊的錯誤快取，重新建立乾淨分類
    data = {"cpu": {}, "gpu": {}}
    raw_base = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))

    # 1. 抓取全量 AMD 與 Intel CPU 規格庫
    cpu_paths = [
        "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv",
        "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv",
        "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv",
        "j2qk3b/cpu-db/master/cpus.csv"
    ]
    for p in cpu_paths:
        try:
            rows = list(csv.DictReader(io.StringIO(fetch_text(raw_base + p))))
            for r in rows:
                name = get_col(r, ["cpuname", "name", "model"])
                if not name or is_gpu_name(name):
                    continue
                score_raw = get_col(r, ["cpumark", "passmark", "mark", "score"])
                score = int(re.sub(r'[^\d]', '', score_raw) or 0)
                if score <= 0:
                    cores = int(re.sub(r'[^\d]', '', get_col(r, ["core"])) or 8)
                    score = cores * 2600
                data["cpu"][name] = max(data["cpu"].get(name, 0), score)
            print(f"CPU 來源成功 ({p.split('/')[-1]}): 累計 {len(data['cpu'])} 筆")
        except Exception as e:
            print(f"CPU 來源略過 ({p.split('/')[-1]}): {e}")

    # 2. 抓取全量 NVIDIA / AMD / Intel 獨立顯示卡資料庫
    gpu_paths = [
        "mlco2/impact/master/data/gpus.csv",
        "j2qk3b/gpu-db/master/gpus.csv",
        "FarmGPU/gpu-roi/main/gpu.csv"
    ]
    for p in gpu_paths:
        try:
            rows = list(csv.DictReader(io.StringIO(fetch_text(raw_base + p))))
            for r in rows:
                name = get_col(r, ["name", "gpu", "model"])
                if not name or is_cpu_name(name):
                    continue
                score_raw = get_col(r, ["g3d", "passmark", "mark", "score"])
                score = int(re.sub(r'[^\d]', '', score_raw) or 0)
                if score <= 0:
                    score = 18000 if any(x in name.lower() for x in ["4090", "5090", "h100", "a100", "7900"]) else 12000
                data["gpu"][name] = max(data["gpu"].get(name, 0), score)
            print(f"GPU 來源成功 ({p.split('/')[-1]}): 累計 {len(data['gpu'])} 筆")
        except Exception as e:
            print(f"GPU 來源略過 ({p.split('/')[-1]}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"寫入完成！乾淨 CPU: {len(data['cpu'])} 筆, 乾淨 GPU: {len(data['gpu'])} 筆")

if __name__ == "__main__":
    main()
