import urllib.request, json, re, csv, io, os

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def is_cpu_name(name):
    n = name.lower()
    return any(k in n for k in ["ryzen", "epyc", "threadripper", "athlon", "phenom", "fx-", "a10-", "a8-", "a6-", "a4-", "core i", "core ultra", "core 3", "core 5", "core 7", "core2", "xeon", "pentium", "celeron", "processor", "apple m"])

def is_gpu_name(name):
    n = name.lower()
    if is_cpu_name(n): return False
    return any(k in n for k in ["rtx", "gtx", "gt ", "gts", "quadro", "tesla", "a100", "a40", "h100", "h200", "b200", "l40", "radeon", "rx ", "hd ", "r9 ", "r7 ", "r5 ", "vega", "instinct", "arc a", "arc b", "arc pro"])

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}
    raw = "https://githubusercontent.com"

    sources = [
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/gpus.csv", data["gpu"], is_gpu_name),
        (raw + "mlco2/impact/master/data/gpus.csv", data["gpu"], is_gpu_name)
    ]

    for url, store, fn in sources:
        try:
            before = len(store)
            for r in csv.DictReader(io.StringIO(fetch_text(url))):
                name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                if name and fn(name):
                    sc_raw = next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")
                    sc = int(re.sub(r'[^\d]', '', sc_raw) or 0)
                    if sc > 0 or name not in store:
                        store[name] = max(store.get(name, 0), sc if sc > 0 else 8500)
            print(f"同步完成 ({url.split('/')[-1]}): 新增 {len(store) - before} 筆（累計 {len(store)} 筆）")
        except Exception as e:
            print(f"來源略過 ({url.split('/')[-1]}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"全量抓檔完成：GPU 共 {len(data['gpu'])} 筆, CPU 共 {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
