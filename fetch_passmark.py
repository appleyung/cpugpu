# ======== [1/2] 基礎設定與 CPU/GPU 名稱過濾器 ========
import urllib.request, json, re, csv, io

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "SiliconBenchPro/3.5"}

def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def is_cpu_name(name):
    n = name.lower()
    if any(k in n for k in ["radeon", "geforce", "rtx", "gtx", "arc a", "arc b", "arc pro", "uhd graphics", "iris", "hd graphics"]):
        return False
    if re.search(r"\b(?:amd\s+)?(?:pro\s+)?a(?:4|6|8|10|12)-\d{4}", n):
        return True
    return any(k in n for k in ["ryzen", "epyc", "threadripper", "athlon", "phenom", "fx-", "core i", "core ultra", "core 3", "core 5", "core 7", "xeon", "pentium", "celeron", "apple m"])

def is_gpu_name(name):
    n = name.lower()
    if is_cpu_name(n): return False
    return any(k in n for k in ["rtx", "gtx", "quadro", "tesla", "a100", "h100", "h200", "b200", "l40", "radeon", "rx ", "vega", "instinct", "arc ", "uhd graphics", "iris", "hd graphics", "apple m", "8060s", "890m", "780m", "680m"])
# ======== [1/2] 過濾器區塊結束 ========
# ======== [2/2] 抓取開源跑分與寫入快取字典 ========
def main():
    data = {"cpu": {}, "gpu": {}}
    gh = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))
    srcs = [
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "gradedSystem/GPU_Price_Specs/main/GPU_benchmarks_v7.csv", data["gpu"], is_gpu_name)
    ]
    for url, store, fn in srcs:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(url))):
                name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                sc = int(re.sub(r"[^\d]", "", next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")) or 0)
                if name and fn(name) and sc > 0:
                    store[name] = max(store.get(name, 0), sc)
        except Exception as e:
            print(f"略過 ({url.split('/')[-1]}): {e}")
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"純跑分字典抓取完成：CPU {len(data['cpu'])} 筆, GPU(含內顯) {len(data['gpu'])} 筆")

if __name__ == "__main__":
    main()
# ======== [2/2] 腳本結束 ========
# ======== [2/2] 抓取開源跑分與寫入快取字典 ========
def main():
    data = {"cpu": {}, "gpu": {}}
    gh = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))
    srcs = [
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name),
        (gh + "gradedSystem/GPU_Price_Specs/main/GPU_benchmarks_v7.csv", data["gpu"], is_gpu_name)
    ]
    for url, store, fn in srcs:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(url))):
                name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                sc = int(re.sub(r"[^\d]", "", next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")) or 0)
                if name and fn(name) and sc > 0:
                    store[name] = max(store.get(name, 0), sc)
        except Exception as e:
            print(f"略過 ({url.split('/')[-1]}): {e}")
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"純跑分字典抓取完成：CPU {len(data['cpu'])} 筆, GPU(含內顯) {len(data['gpu'])} 筆")

if __name__ == "__main__":
    main()
# ======== [2/2] 腳本結束 ========
