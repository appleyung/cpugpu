import urllib.request, json, re, csv, io, os, html

CACHE_FILE = "cache_passmark.json"
CURSOR_FILE = "fetch_cursor.json"
BATCH_SIZE = 100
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

def collect_all_items(urls, filter_fn, is_html=False):
    items = []
    for u in urls:
        try:
            txt = fetch_text(u)
            if is_html:
                for row in re.findall(r'<tr[^>]*>(.*?)</tr>', txt, flags=re.S | re.I):
                    cols = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S | re.I)]
                    if len(cols) >= 2:
                        name, sc = html.unescape(cols[0]).strip(), int(re.sub(r'[^\d]', '', cols[1]) or 0)
                        if name and sc > 0 and filter_fn(name): items.append((name, sc))
            else:
                for r in csv.DictReader(io.StringIO(txt)):
                    name = next((str(v).strip() for k, v in r.items() if k and v and any(w in k.lower() for w in ["name", "model", "cpu", "gpu"])), "")
                    if name and filter_fn(name):
                        sc = int(re.sub(r'[^\d]', '', next((str(v) for k, v in r.items() if k and v and any(w in k.lower() for w in ["mark", "score", "passmark", "g3d"])), "")) or 0)
                        items.append((name, sc if sc > 0 else 8500))
        except Exception as e:
            print(f"來源略過 ({u.split('/')[-1]}): {e}")
    return list(dict.fromkeys(items))

def process_chunk(pool, store, offset, label):
    total = len(pool)
    if total == 0: return 0
    start = offset if offset < total else 0
    end = min(start + BATCH_SIZE, total)
    for name, sc in pool[start:end]:
        store[name] = max(store.get(name, 0), sc)
    next_offset = end if end < total else 0
    print(f"[{label}] 本次處理區間：{start} ~ {end-1}（共 {total} 項），下次起點：{next_offset}")
    return next_offset

def main():
    data = json.load(open(CACHE_FILE, "r", encoding="utf-8")) if os.path.exists(CACHE_FILE) else {"cpu": {}, "gpu": {}}
    cursor = json.load(open(CURSOR_FILE, "r", encoding="utf-8")) if os.path.exists(CURSOR_FILE) else {"gpu_offset": 0, "cpu_offset": 0}
    raw = "https://githubusercontent.com"

    gpu_pool = collect_all_items(["https://videocardbenchmark.net"], is_gpu_name, True)
    gpu_pool += collect_all_items([raw + "felixsteinke/cpu-spec-dataset/main/dataset/gpus.csv", raw + "mlco2/impact/master/data/gpus.csv"], is_gpu_name, False)

    cpu_pool = collect_all_items(["https://cpubenchmark.net"], is_cpu_name, True)
    cpu_pool += collect_all_items([raw + "felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", raw + "felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", raw + "felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"], is_cpu_name, False)

    cursor["gpu_offset"] = process_chunk(gpu_pool, data["gpu"], cursor.get("gpu_offset", 0), "GPU")
    cursor["cpu_offset"] = process_chunk(cpu_pool, data["cpu"], cursor.get("cpu_offset", 0), "CPU")

    with open(CACHE_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
    with open(CURSOR_FILE, "w", encoding="utf-8") as f: json.dump(cursor, f, ensure_ascii=False, indent=2)
    print(f"累計快取：GPU {len(data['gpu'])} 筆, CPU {len(data['cpu'])} 筆")

if __name__ == "__main__":
    main()
