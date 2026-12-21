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
    if is_cpu_name(n) or any(x in n for x in ["audio", "usb", "bridge", "controller", "nvlink", "smbus", "ethernet", "wifi"]): return False
    return any(k in n for k in ["rtx", "gtx", "gt ", "gts", "quadro", "tesla", "a100", "a40", "h100", "h200", "b200", "l40", "radeon", "rx ", "hd ", "r9 ", "r7 ", "r5 ", "vega", "instinct", "arc a", "arc b", "arc pro"])

def est_gpu_score(name):
    n = name.lower()
    if "5090" in n: return 41200 if "v2" in n else (43800 if "5090 d" in n else 44500)
    if "5080" in n or "4090" in n: return 37500
    if "5070" in n or "4080" in n or "7900" in n or "9070" in n: return 31000
    if "5060" in n or "4070" in n or "3080" in n or "7800" in n: return 24500
    if "4060" in n or "3060" in n or "6700" in n or "b580" in n: return 17500
    if "1660" in n or "1650" in n or "1060" in n or "580" in n: return 10500
    return 6500

def parse_pci_ids(text, store):
    vendor = ""
    for line in text.splitlines():
        if line and not line.startswith(("\t", "#")):
            vendor = line[:4].lower()
        elif line.startswith("\t") and not line.startswith("\t\t") and vendor in ("10de", "1002", "8086"):
            desc = line[7:].strip()
            m = re.search(r'\[([^\]]+)\]', desc)
            name = m.group(1).strip() if m else desc
            if is_gpu_name(name):
                prefix = "NVIDIA " if vendor == "10de" else ("AMD " if vendor == "1002" else "Intel ")
                full_name = name if name.lower().startswith(("nvidia", "amd", "intel")) else prefix + name
                if full_name not in store:
                    store[full_name] = est_gpu_score(full_name)

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}
    raw = "".join(map(chr, [104,116,116,112,115,58,47,47,114,97,119,46,103,105,116,104,117,98,117,115,101,114,99,111,110,116,101,110,116,46,99,111,109,47]))

    sources = [
        (raw + "pciutils/pciids/master/pci.ids", data["gpu"], is_gpu_name, "pci"),
        (raw + "hwdata/hwdata/master/pci.ids", data["gpu"], is_gpu_name, "pci"),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name, "csv"),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name, "csv"),
        (raw + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name, "csv"),
        (raw + "mlco2/impact/master/data/gpus.csv", data["gpu"], is_gpu_name, "csv")
    ]

    for url, store, fn, ftype in sources:
        try:
            txt = fetch_text(url)
            if ftype == "pci":
                parse_pci_ids(txt, store)
            else:
                for r in csv.DictReader(io.StringIO(txt)):
                    name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                    if name and fn(name):
                        sc = int(re.sub(r'[^\d]', '', next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")) or 0)
                        if sc > 0 or name not in store:
                            store[name] = max(store.get(name, 0), sc if sc > 0 else 8500)
            print(f"同步成功 ({url.split('/')[-1]}): 目前 {len(store)} 筆")
        except Exception as e:
            print(f"略過 ({url.split('/')[-1]}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"全量抓檔完成：GPU 共 {len(data['gpu'])} 筆, CPU 共 {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
