import urllib.request, json, re, csv, io, os

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

LATEST_BASELINE = {
    "gpu": {
        "NVIDIA GeForce RTX 5090": 44500, "NVIDIA GeForce RTX 5080": 36800,
        "NVIDIA GeForce RTX 5070 Ti": 32500, "NVIDIA GeForce RTX 5070": 28800,
        "NVIDIA GeForce RTX 5060 Ti": 23500, "NVIDIA GeForce RTX 4090": 38900,
        "NVIDIA GeForce RTX 4080 SUPER": 34800, "NVIDIA GeForce RTX 4070 Ti SUPER": 31800,
        "NVIDIA GeForce RTX 4070 SUPER": 30100, "NVIDIA GeForce RTX 3090 Ti": 29500,
        "NVIDIA GeForce RTX 3060 12GB": 17100, "NVIDIA GeForce GTX 1660 SUPER": 12800,
        "AMD Radeon RX 9070 XT": 31200, "AMD Radeon RX 9070": 27600,
        "AMD Radeon RX 7900 XTX": 31900, "AMD Radeon RX 7900 XT": 29200,
        "AMD Radeon RX 7800 XT": 24600, "AMD Radeon RX 6950 XT": 26800,
        "AMD Radeon HD 7850": 3780, "Intel Arc B580": 18200, "Intel Arc A770": 16400
    },
    "cpu": {
        "AMD Ryzen 9 9950X3D": 68500, "AMD Ryzen 9 9950X": 66800,
        "AMD Ryzen 7 9800X3D": 40500, "AMD Ryzen 9 7950X3D": 62500,
        "AMD Ryzen 7 7800X3D": 34200, "AMD Ryzen 7 5800X3D": 28400,
        "AMD FX-9590 Eight-Core": 6980, "AMD FX-8350 Eight-Core": 5960,
        "AMD FX-6300 Six-Core": 4120, "AMD Phenom II X6 1100T": 3650,
        "AMD Phenom II X4 965": 2480, "AMD A10-7850K APU": 3150,
        "Intel Core Ultra 9 285K": 67900, "Intel Core Ultra 7 265K": 59200,
        "Intel Core i9-14900K": 60200, "Intel Core i7-14700K": 53400
    }
}

def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def get_col(row, keywords):
    for k, v in row.items():
        if k and v is not None:
            ck = k.lower().replace(" ", "").replace("_", "")
            if any(kw in ck for kw in keywords): return str(v).strip()
    return ""

def is_cpu_name(name):
    n = name.lower()
    return any(k in n for k in ["ryzen", "epyc", "threadripper", "athlon", "phenom", "fx-", "a10-", "a8-", "a6-", "core i", "core ultra", "core 3", "core 5", "core 7", "xeon", "pentium", "celeron", "processor", "apple m"])

def is_gpu_name(name):
    n = name.lower()
    if is_cpu_name(n): return False
    return any(k in n for k in ["rtx", "gtx", "gt ", "quadro", "tesla", "a100", "a40", "h100", "h200", "l40", "radeon", "rx ", "hd ", "r9 ", "r7 ", "instinct", "arc a", "arc b", "arc pro"])

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}
    raw_base = "https://githubusercontent.com"
    for k, v in LATEST_BASELINE["gpu"].items(): data["gpu"][k] = max(data["gpu"].get(k, 0), v)
    for k, v in LATEST_BASELINE["cpu"].items(): data["cpu"][k] = max(data["cpu"].get(k, 0), v)

    for p in ["mlco2/impact/master/data/gpus.csv", "j2qk3b/gpu-db/master/gpus.csv", "FarmGPU/gpu-roi/main/gpu.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(raw_base + p))):
                name = get_col(r, ["name", "gpu", "model"])
                if not name or not is_gpu_name(name): continue
                sc = int(re.sub(r'[^\d]', '', get_col(r, ["g3d", "passmark", "mark", "score"])) or 0)
                if sc <= 0: sc = 18000 if any(x in name.lower() for x in ["4090", "5090", "h100", "a100", "7900"]) else 12000
                data["gpu"][name] = max(data["gpu"].get(name, 0), sc)
        except Exception as e: print(f"GPU 略過 ({p}): {e}")

    for p in ["felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(raw_base + p))):
                name = get_col(r, ["cpuname", "name", "model"])
                if not name or not is_cpu_name(name): continue
                sc = int(re.sub(r'[^\d]', '', get_col(r, ["cpumark", "passmark", "mark", "score"])) or 0)
                if sc <= 0: sc = int(re.sub(r'[^\d]', '', get_col(r, ["core"])) or 8) * 2600
                data["cpu"][name] = max(data["cpu"].get(name, 0), sc)
        except Exception as e: print(f"CPU 略過 ({p}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"抓檔完成：GPU {len(data['gpu'])} 筆, CPU {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
