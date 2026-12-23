# ==================== [1/2] fetch_opensource_bench.py: 開源 CPU 多核/單核基準抓取 ====================
import csv, glob, io, json, os, re, urllib.request
from spec_utils import fetch_text, build_url, norm_key, safe_float

def cpu_bench_keys(raw_name):
    s = re.sub(r"\s+with\s+radeon.*$|\s+\d{1,3}-core\s+processor.*$", "", str(raw_name or ""), flags=re.I)
    k1 = norm_key(s)
    k2 = re.sub(r"(?:apu|desktop|mobile|edition)$", "", k1)
    return {k for k in (k1, k2) if k}

def fetch_opensource_cpus(base_dir):
    cpu_map, cpu_texts = {}, []
    gh_raw = ".".join(["raw", "githubusercontent", "com"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv", "/felixsteinke/cpu-spec-dataset/master/dataset/benchmark-cpus.csv"]:
        try:
            raw = fetch_text(build_url(gh_raw, p), timeout=25)
            if not raw.lstrip().startswith("<") and len(raw) > 500:
                cpu_texts.append(raw)
                break
        except Exception:
            pass
    if not cpu_texts:
        local_cpu = os.path.join(base_dir, "source", "benchmark-cpus.csv")
        if os.path.exists(local_cpu):
            cpu_texts.append(open(local_cpu, "r", encoding="utf-8-sig", errors="ignore").read())
            print("✓ CPU 線上未取得，改用本機備援: source/benchmark-cpus.csv")
    for txt in cpu_texts:
        sep = ";" if txt[:500].count(";") > txt[:500].count(",") else ("\t" if "\t" in txt[:500] else ",")
        rows = list(csv.reader(io.StringIO(txt), delimiter=sep))
        if not rows:
            continue
        hdr = [re.sub(r"[^a-z0-9]", "", h.lower()) for h in rows[0]]
        has_hdr = any(x in hdr for x in ("name", "cpuname", "cpumark", "multithread", "score"))
        m_idx = next((i for i, h in enumerate(hdr) if h in ("cpumark", "multithread", "multicore", "score")), -1)
        s_idx = next((i for i, h in enumerate(hdr) if h in ("threadmark", "singlethread", "singlecore")), -1)
        for row in (rows[1:] if has_hdr else rows):
            if len(row) < 2:
                continue
            keys = cpu_bench_keys(row[0])
            if not keys:
                continue
            if has_hdr and 0 <= m_idx < len(row):
                mc, sc = int(safe_float(row[m_idx])), (int(safe_float(row[s_idx])) if 0 <= s_idx < len(row) else 0)
            else:
                nums = [int(safe_float(x)) for x in row[1:] if re.fullmatch(r"[\d,]+(?:\.\d+)?", str(x or "").strip()) and safe_float(x) >= 50]
                mc, sc = (nums[-2], nums[-1]) if len(nums) >= 2 else ((nums[0], 0) if nums else (0, 0))
            if mc > 0:
                for k in keys:
                    prev = cpu_map.get(k, {"multi": 0, "single": 0})
                    cpu_map[k] = {"multi": max(prev["multi"], mc), "single": max(prev["single"], sc)}
    return cpu_map
# ==================== [1/2] fetch_opensource_bench.py 結束 ====================

# ==================== [2/2] fetch_opensource_bench.py: GPU/內顯基準抓取與匯出 ====================
def fetch_opensource_gpus(base_dir):
    gpu_map, csv_texts, od_host = {}, [], ".".join(["opendata", "blender", "org"])
    for ep in ("/benchmarks/query/?blender_version=5.3.0&group_by=device_name&format=csv", "/benchmarks/query/?group_by=device_name&format=csv"):
        try:
            req = urllib.request.Request(build_url(od_host, ep), headers={"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"})
            txt = urllib.request.urlopen(req, timeout=20).read().decode("utf-8-sig", errors="ignore")
            if not txt.lstrip().startswith("<") and "Device Name" in txt and "Median Score" in txt:
                csv_texts.append(txt)
                break
        except Exception:
            pass
    if not csv_texts:
        for fn in glob.glob(os.path.join(base_dir, "source", "*.csv")) + glob.glob(os.path.join(base_dir, "*.csv")):
            if os.path.basename(fn) in ("data.csv", "benchmark-cpus.csv", "amd-cpus.csv", "intel-cpus.csv", "cpuworld-cpus.csv"):
                continue
            t = open(fn, "r", encoding="utf-8-sig", errors="ignore").read()
            if not t.lstrip().startswith("<") and "Device Name" in t and "Median Score" in t:
                csv_texts.append(t)
                print(f"✓ GPU 線上未取得，改用本機備援: {os.path.basename(fn)}")
    for txt in csv_texts:
        for r in csv.DictReader(io.StringIO(txt)):
            dev, sc = re.sub(r"\s+", " ", str(r.get("Device Name") or "")).strip(), safe_float(r.get("Median Score"))
            if dev and sc > 0 and not re.search(r"\b(Core i[3579]|Core Ultra|Xeon|EPYC|Threadripper|Ryzen [3579]|Ryzen AI|Celeron|Pentium|Oryon)\b", dev, re.I):
                gpu_map[dev] = int(round(sc))
    return gpu_map

if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    cpus, gpus = fetch_opensource_cpus(base), fetch_opensource_gpus(base)
    with open(os.path.join(base, "cache_opensource_bench.json"), "w", encoding="utf-8") as f:
        json.dump({"cpu": cpus, "gpu": gpus}, f, ensure_ascii=False, indent=2)
    print(f"=== 開源基準更新完成：CPU {len(cpus)} 筆、GPU/內顯 {len(gpus)} 筆 ===")
# ==================== [2/2] fetch_opensource_bench.py 結束 ====================

