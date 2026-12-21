import urllib.request, json, re, csv, io, os, html

CACHE_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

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

def parse_passmark_html(raw_html, target_dict, filter_fn):
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', raw_html, flags=re.S | re.I)
    for row in rows:
        cols = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S | re.I)]
        if len(cols) >= 2:
            name = html.unescape(cols[0]).strip()
            score_str = re.sub(r'[^\d]', '', cols[1])
            if name and score_str and filter_fn(name):
                sc = int(score_str)
                if sc > 0: target_dict[name] = max(target_dict.get(name, 0), sc)

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}

    # 1. 全自動抓取 PassMark 官方全量 CPU & GPU 跑分總表
    pm_sources = [
        ("https://cpubenchmark.net", data["cpu"], is_cpu_name, "PassMark CPU 全表"),
        ("https://videocardbenchmark.net", data["gpu"], is_gpu_name, "PassMark GPU 全表")
    ]
    for url, store, fn, label in pm_sources:
        try:
            before = len(store)
            parse_passmark_html(fetch_text(url), store, fn)
            print(f"{label} 同步成功：新增/更新 {len(store) - before} 筆（累計 {len(store)} 筆）")
        except Exception as e:
            print(f"{label} 略過：{e}")

    # 2. 補充開源硬體資料庫 CSV（防官方頁面暫時限流）
    raw_base = "https://githubusercontent.com"
    csv_sources = [
        (raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", data["cpu"], is_cpu_name),
        (raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", data["cpu"], is_cpu_name),
        (raw_base + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", data["cpu"], is_cpu_name),
        (raw_base + "mlco2/impact/master/data/gpus.csv", data["gpu"], is_gpu_name)
    ]
    for url, store, fn in csv_sources:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(url))):
                name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                if name and fn(name) and name not in store:
                    sc_raw = next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")
                    sc = int(re.sub(r'[^\d]', '', sc_raw) or 0)
                    store[name] = sc if sc > 0 else 10000
        except Exception as e:
            print(f"CSV 備援略過 ({url.split('/')[-1]}): {e}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"全量抓檔完成：GPU 共 {len(data['gpu'])} 筆, CPU 共 {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
