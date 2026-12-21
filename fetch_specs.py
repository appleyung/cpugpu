import urllib.request
import csv
import io
import json
import os
import re

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def norm_key(s):
    x = str(s).lower().split("@")[0]
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "with", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def pick(row, keywords):
    for k, v in row.items():
        if not k or v is None:
            continue
        ck = re.sub(r'[^a-z0-9]+', '', k.lower())
        for kw in keywords:
            if kw in ck:
                val = str(v).strip()
                if val and val.lower() not in ["na", "n/a", "none", "null", "-", "unknown"]:
                    return val
    return ""

def fmt_clk(val):
    if not val:
        return ""
    m = re.search(r'(\d+(?:\.\d+)?)', val)
    if not m:
        return ""
    num = float(m.group(1))
    if "mhz" in val.lower() or num > 100:
        num = num / 1000.0
    return f"{num:.2f}".rstrip("0").rstrip(".") + " GHz"

def fetch_csv(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return list(csv.DictReader(io.StringIO(resp.read().decode("utf-8", errors="ignore"))))

def parse_gpu_row(r):
    name = pick(r, ["gpuname", "name", "model", "gpu"])
    if not name:
        return "", {}
    return norm_key(name), {
        "name": name,
        "vram": pick(r, ["memorysize", "vram", "memory"]),
        "bandwidth": pick(r, ["memorybandwidth", "bandwidth"]),
        "tdp": pick(r, ["tdp", "power", "boardpower"]),
        "codename": pick(r, ["architecture", "codename", "gpu"])
    }

def parse_cpu_row(r):
    name = pick(r, ["cpuname", "name", "model", "processor"])
    if not name:
        return "", {}
    return norm_key(name), {
        "name": name,
        "cores": re.sub(r'[^\d]', '', pick(r, ["ofcores", "cores", "totalcores", "numcores"])),
        "threads": re.sub(r'[^\d]', '', pick(r, ["ofthreads", "threads", "totalthreads", "numthreads"])),
        "baseclock": fmt_clk(pick(r, ["basefrequency", "baseclock", "clock", "frequency"])),
        "boostclock": fmt_clk(pick(r, ["maxturbo", "boostfrequency", "boostclock", "turboclock"])),
        "l2": pick(r, ["l2cache", "l2"]),
        "l3": pick(r, ["l3cache", "l3", "cache"]),
        "tdp": pick(r, ["tdp", "thermaldesignpower", "power"]),
        "codename": pick(r, ["codename", "microarchitecture", "architecture"])
    }

def merge_record(store, key, item):
    if not key:
        return
    if key not in store:
        store[key] = item
    else:
        for k, v in item.items():
            if v and not store[key].get(k):
                store[key][k] = v

def main():
    base = "https://githubusercontent.com"
    gpu_urls = [
        base + "mlco2/impact/master/data/gpus.csv",
        base + "felixsteinke/cpu-spec-dataset/main/dataset/gpus.csv"
    ]
    cpu_urls = [
        base + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv",
        base + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv",
        base + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"
    ]

    old = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"gpu": [], "cpu": []}
    gpu_store = {norm_key(x.get("name", "")): x for x in old.get("gpu", []) if x.get("name")}
    cpu_store = {norm_key(x.get("name", "")): x for x in old.get("cpu", []) if x.get("name")}

    for u in gpu_urls:
        try:
            rows = fetch_csv(u)
            for r in rows:
                k, item = parse_gpu_row(r)
                merge_record(gpu_store, k, item)
            print(f"GPU 來源成功 ({u.split('/')[-1]}): {len(rows)} 筆")
        except Exception as e:
            print(f"GPU 來源略過 ({u.split('/')[-1]}): {e}")

    for u in cpu_urls:
        try:
            rows = fetch_csv(u)
            for r in rows:
                k, item = parse_cpu_row(r)
                merge_record(cpu_store, k, item)
            print(f"CPU 來源成功 ({u.split('/')[-1]}): {len(rows)} 筆")
        except Exception as e:
            print(f"CPU 來源略過 ({u.split('/')[-1]}): {e}")

    out = {"gpu": list(gpu_store.values()), "cpu": list(cpu_store.values())}
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"cache_specs.json 更新完成：GPU {len(out['gpu'])} 筆, CPU {len(out['cpu'])} 筆")

if __name__ == "__main__":
    main()
