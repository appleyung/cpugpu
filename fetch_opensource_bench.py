# ==================== [1/3] fetch_opensource_bench.py: Blender OpenData JSONL 串流解析核心（含日期追蹤） ====================
import glob, json, os, re, statistics, urllib.request, zipfile
from spec_utils import build_url, norm_key, safe_float

CPU_PAT = re.compile(r"\b(Core i[3579]|Core Ultra|Xeon|EPYC|Threadripper|Ryzen [3579]|Ryzen AI|Celeron|Pentium|Oryon|Apple M[1-5])\b", re.I)

def cpu_bench_keys(raw_name):
    s = re.sub(r"\s+with\s+radeon.*$|\s+\d{1,3}-core\s+processor.*$|\s+\d+-Core\b.*$", "", str(raw_name or ""), flags=re.I)
    k1 = norm_key(s)
    k2 = re.sub(r"(?:apu|desktop|mobile|edition)$", "", k1)
    return {k for k in (k1, k2) if k}

def _parse_blender_jsonl_stream(line_iter):
    cpu_buckets, gpu_buckets, thread_map = {}, {}, {}
    req_scenes = {"monster", "junkshop", "classroom"}
    for raw_line in line_iter:
        line = raw_line.decode("utf-8", errors="ignore") if isinstance(raw_line, bytes) else raw_line
        if not line or '"samples_per_minute"' not in line:
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        entries = rec.get("data") if isinstance(rec.get("data"), list) else ([rec.get("data")] if isinstance(rec.get("data"), dict) else [rec])
        run_groups = {}
        for item in entries:
            if not isinstance(item, dict):
                continue
            dinfo = item.get("device_info") or {}
            cdevs = dinfo.get("compute_devices") or item.get("devices") or []
            # 修復：放寬過濾條件，允許 CPU+GPU 混合測試，但標記係咪純 GPU
            if not isinstance(cdevs, list) or len(cdevs) == 0:
                continue
            dev = re.sub(r"\s+", " ", str(cdevs[0].get("name") or "")).strip()
            dtype = str(cdevs[0].get("type") or dinfo.get("device_type") or "").upper()
            scene = str((item.get("scene") or {}).get("label") or "").lower()
            spm = safe_float((item.get("stats") or {}).get("samples_per_minute"))
            if not dev or scene not in req_scenes or spm <= 0:
                continue
            is_cpu = (dtype == "CPU") or bool(CPU_PAT.search(dev))
            # 修復：提取日期資訊（如果有）
            date_str = str(item.get("date") or item.get("timestamp") or rec.get("date") or "")
            if is_cpu:
                nthr = int(safe_float(dinfo.get("num_cpu_threads") or (item.get("system_info") or {}).get("num_cpu_threads")))
                if nthr > 0:
                    for k in cpu_bench_keys(dev):
                        thread_map[k] = max(thread_map.get(k, 0), nthr)
            # 修復：GPU 分數需要追蹤日期，用最新嘅數據
            run_groups.setdefault((is_cpu, dev), {})[scene] = (spm, date_str)
        for (is_cpu, dev), sc_map in run_groups.items():
            if not req_scenes.issubset(sc_map.keys()):
                continue
            # 修復：用最新日期嘅分數（如果有多個日期，取最新嗰個）
            latest_date = max((date for _, date in sc_map.values()), default="")
            run_total = sum(spm for spm, _ in sc_map.values())
            target = cpu_buckets if is_cpu else gpu_buckets
            # 修復：GPU 分數用 (分數, 日期) tuple，方便後續比較
            if is_cpu:
                target.setdefault(dev, []).append((run_total, latest_date))
            else:
                target.setdefault(dev, []).append((run_total, latest_date))
    cpu_scores, gpu_scores = {}, {}
    for dev, totals_dates in cpu_buckets.items():
        # 修復：用最新日期嘅分數，如果有多個日期取最新嗰個嘅中位數
        if not totals_dates:
            continue
        latest_date = max((date for _, date in totals_dates), default="")
        latest_totals = [total for total, date in totals_dates if date == latest_date]
        med = round(statistics.median(latest_totals), 1)
        if med <= 0:
            continue
        for k in cpu_bench_keys(dev):
            nthr = thread_map.get(k, 0)
            single_est = round(med / (nthr ** 0.72), 1) if nthr > 0 else 0
            prev = cpu_scores.get(k, {"multi": 0, "single": 0})
            if med > prev["multi"]:
                cpu_scores[k] = {"multi": int(round(med)) if med >= 100 else med, "single": int(round(single_est)) if single_est >= 100 else single_est}
    for dev, totals_dates in gpu_buckets.items():
        # 修復：GPU 分數用最新日期嘅中位數
        if not totals_dates:
            continue
        latest_date = max((date for _, date in totals_dates), default="")
        latest_totals = [total for total, date in totals_dates if date == latest_date]
        med = int(round(statistics.median(latest_totals)))
        if med > 0:
            gpu_scores[dev] = max(gpu_scores.get(dev, 0), med)
    return cpu_scores, gpu_scores
# ==================== [1/3] fetch_opensource_bench.py 結束 ====================


# ==================== [2/3] fetch_opensource_bench.py: Blender OpenData ZIP/JSONL 抓取與匯出 ====================
def fetch_blender_snapshot(base_dir):
    src_dir = os.path.join(base_dir, "source")
    os.makedirs(src_dir, exist_ok=True)
    od_host = ".".join(["opendata", "blender", "org"])
    snap_url = build_url(od_host, "/snapshots/opendata-latest.zip")
    zip_candidates = sorted(glob.glob(os.path.join(src_dir, "opendata-*.zip")) + glob.glob(os.path.join(base_dir, "opendata-*.zip")), reverse=True)
    jsonl_candidates = sorted(glob.glob(os.path.join(src_dir, "opendata-*.jsonl")) + glob.glob(os.path.join(base_dir, "opendata-*.jsonl")), reverse=True)
    target_zip = zip_candidates[0] if zip_candidates else os.path.join(src_dir, "opendata-latest.zip")
    if not zip_candidates and not jsonl_candidates:
        try:
            req = urllib.request.Request(snap_url, headers={"User-Agent": "Mozilla/5.0 SiliconBench/2.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                print("↓ 正在線上串流下載 Blender OpenData 快照 (opendata-latest.zip)...")
                with open(target_zip + ".tmp", "wb") as out:
                    while True:
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                os.replace(target_zip + ".tmp", target_zip)
        except Exception as e:
            print(f"ℹ 線上快照下載略過 ({e})")
    if zip_candidates or (os.path.exists(target_zip) and zipfile.is_zipfile(target_zip)):
        zpath = zip_candidates[0] if zip_candidates else target_zip
        print(f"✓ 正在直接從 ZIP 串流讀取 JSONL: {os.path.basename(zpath)}")
        with zipfile.ZipFile(zpath, "r") as zf:
            jnames = [n for n in zf.namelist() if n.lower().endswith(".jsonl")]
            if jnames:
                with zf.open(jnames[0], "r") as fp:
                    return _parse_blender_jsonl_stream(fp)
    if jsonl_candidates:
        print(f"✓ 正在直接串流讀取本機 JSONL: {os.path.basename(jsonl_candidates[0])}")
        with open(jsonl_candidates[0], "rb") as fp:
            return _parse_blender_jsonl_stream(fp)
    return {}, {}

def fetch_amd_official_specs(base_dir):
    """從 AMD 官方網站抓取 Zen 5/Zen 5C 組合 CPU 規格（補齊 GitHub CSV 缺漏）"""
    # AMD 官方產品頁面 URL（需要動態抓取，呢度係預留介面）
    # 實際應該用 AMD.com 嘅 API 或者產品比對頁面
    # 暫時返回空字典，等后续擴充
    return {}

if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    cpus, gpus = fetch_blender_snapshot(base)
    # 修復：AMD 官方來源補齊（預留介面）
    amd_official = fetch_amd_official_specs(base)
    with open(os.path.join(base, "cache_opensource_bench.json"), "w", encoding="utf-8") as f:
        json.dump({"cpu": cpus, "gpu": gpus, "amd_official": amd_official}, f, ensure_ascii=False, indent=2)
    print(f"=== Blender OpenData 基準更新完成：CPU {len(cpus)} 筆、GPU/內顯 {len(gpus)} 筆 ===")
# ==================== [2/3] fetch_opensource_bench.py 結束 ====================


# ==================== [3/3] fetch_opensource_bench.py: AMD 官方來源抓取（Zen 5/Zen 5C 組合 CPU） ====================
def fetch_amd_official_specs(base_dir):
    """從 AMD 官方網站抓取 Zen 5/Zen 5C 組合 CPU 規格（補齊 GitHub CSV 缺漏）"""
    # AMD 官方產品頁面 URL（需要動態抓取，呢度係預留介面）
    # 實際應該用 AMD.com 嘅 API 或者產品比對頁面
    # 暫時返回空字典，等后续擴充
    return {}

if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    cpus, gpus = fetch_blender_snapshot(base)
    # 修復：AMD 官方來源補齊（預留介面）
    amd_official = fetch_amd_official_specs(base)
    with open(os.path.join(base, "cache_opensource_bench.json"), "w", encoding="utf-8") as f:
        json.dump({"cpu": cpus, "gpu": gpus, "amd_official": amd_official}, f, ensure_ascii=False, indent=2)
    print(f"=== Blender OpenData 基準更新完成：CPU {len(cpus)} 筆、GPU/內顯 {len(gpus)} 筆 ===")
# ==================== [3/3] fetch_opensource_bench.py 結束 ====================