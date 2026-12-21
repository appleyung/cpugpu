import urllib.request
import csv
import io
import json
import os

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_csv(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = resp.read().decode("utf-8", errors="ignore")
        return list(csv.DictReader(io.StringIO(text)))

def main():
    raw_base = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))
    
    cpu_paths = [
        "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv",
        "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv",
        "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"
    ]
    
    gpu_paths = [
        "mlco2/impact/master/data/gpus.csv",
        "j2qk3b/gpu-db/master/gpus.csv",
        "FarmGPU/gpu-roi/main/gpu.csv"
    ]

    all_cpus = []
    for p in cpu_paths:
        try:
            rows = fetch_csv(raw_base + p)
            all_cpus.extend(rows)
            print(f"CPU 規格讀取成功 ({p.split('/')[-1]}): {len(rows)} 筆")
        except Exception as e:
            print(f"CPU 規格略過 ({p}): {e}")

    all_gpus = []
    for p in gpu_paths:
        try:
            rows = fetch_csv(raw_base + p)
            all_gpus.extend(rows)
            print(f"GPU 規格讀取成功 ({p.split('/')[-1]}): {len(rows)} 筆")
        except Exception as e:
            print(f"GPU 規格略過 ({p}): {e}")

    old_data = {"cpu": [], "gpu": []}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            pass

    final_data = {
        "cpu": all_cpus if all_cpus else old_data.get("cpu", []),
        "gpu": all_gpus if all_gpus else old_data.get("gpu", [])
    }

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)
    print(f"cache_specs.json 更新完成：CPU {len(final_data['cpu'])} 筆, GPU {len(final_data['gpu'])} 筆")

if __name__ == "__main__":
    main()

