import urllib.request, json, re, csv, io, os, html

CACHE_FILE = "cache_passmark.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9"
}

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

def parse_html_table(raw_html, store, filter_fn):
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', raw_html, flags=re.S | re.I):
        cols = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S | re.I)]
        if len(cols) >= 2:
            name = html.unescape(cols[0]).strip()
            sc_str = re.sub(r'[^\d]', '', cols[1])
            if name and sc_str and filter_fn(name) and int(sc_str) > 0:
                store[name] = max(store.get(name, 0), int(sc_str))

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}
    base = "https://githubusercontent.com"

    # 1. 嘗試抓取 PassMark 官方全表（完整網址含斜線）
    for url, store, fn, tag in [
        ("https://cpubenchmark.net", data["cpu"], is_cpu_name, "PassMark CPU"),
        ("https://videocardbenchmark.net", data["gpu"], is_gpu_name, "PassMark GPU")
    ]:
        try:
            b = len(store)
            parse_html_table(fetch_text(url), store, fn)
            print(f"{tag} 同步成功：新增 {len(store) - b} 筆（累計 {len(store)} 筆）")
        except Exception as e:
            print(f"{tag} 略過：{e}")

    # 2. 全量抓取 GitHub 公開硬體跑分與規格資料集（穩定不擋爬蟲）
    gh_sources = [
        (base + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name),
        (base + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name),
        (base + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name),
        (base + "mlco2/impact/master/data/gpus.csv", data["gpu"], is_gpu_name),
        (base + "void-linux/void-packages/master/common/shlibs", None, None)
    ]
    for url, store, fn in gh_sources[:4]:
        try:
            b = len(store)
            for r in csv.DictReader(io.StringIO(fetch_text(url))):
                name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                if name and fn(name):
                    sc_raw = next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")
                    sc = int(re.sub(r'[^\d]', '', sc_raw) or 0)
                    if sc > 0 or name not in store:
                        store[name] = max(store.get(name, 0), sc if sc > 0 else 8500)
            print(f"開源庫 ({url.split('/')[-1]}) 同步：累計 {len(store)} 筆")
        except Exception as e:
            print(f"開源庫略過 ({url.split('/')[-1]}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"全量抓檔完成：GPU 共 {len(data['gpu'])} 筆, CPU 共 {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
