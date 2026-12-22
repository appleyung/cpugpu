import json, csv, re, os
from spec_utils import SCHEMA_35, new_item, norm_key, parse_int, parse_mem_max

PASSMARK_FILE, OUTPUT_CSV, OUTPUT_JSON = "cache_passmark.json", "data.csv", "data.json"
CPU_CACHES = ["cache_cpu_amd.json", "cache_cpu_nvidia.json", "cache_cpu_intel.json"]
GPU_CACHES = ["cache_gpu_amd.json", "cache_gpu_nvidia.json", "cache_gpu_intel.json"]
APPLE_CACHE = "cache_apple.json"

def safe_float(s):
    m = re.search(r"\d+(?:\.\d+)?", str(s or ""))
    return float(m.group(0)) if m else 0.0

def upgrade_record(r, default_type="CPU"):
    if "boost_clock" in r and "platform" in r:
        item = new_item(**r)
    else:
        name = r.get("name") or r.get("cpuname") or r.get("model") or ""
        mtype, mspd = parse_mem_max(f"{r.get('memorytype', '')} {r.get('memoryspeed', '')}")
        ig = re.sub(r"\(.*?\)", "", r.get("igpu") or "").strip() or None
        item = new_item(
            type=default_type, brand="Apple" if "apple" in name.lower() else (r.get("brand") or ""),
            series="M-Series" if "apple" in name.lower() else None, name=name, source=r.get("source"),
            codename=r.get("codename"), cores=parse_int(r.get("cores")), threads=parse_int(r.get("threads")),
            boost_clock=r.get("boostclock"), base_clock=r.get("baseclock"),
            l1_cache=r.get("l1cache"), l2_cache=r.get("l2cache"), l3_cache=r.get("l3cache"),
            tdp=r.get("tdp"), socket=r.get("socket"), pcie=r.get("pcie"),
            vram=parse_int(r.get("vram") or r.get("maxmemory")), memory_type=mtype, max_memory_speed=mspd,
            has_igpu=bool(ig), igpu_model=ig, platform="移動平台" if "apple" in name.lower() else "個人電腦",
            cpu_score=parse_int(r.get("cpuscore")), gpu_score=parse_int(r.get("igpuscore") or r.get("gpuscore")),
            ai_q4_8b=r.get("bench9b"), ai_q4_14b=r.get("bench12b"), ai_q4_32b=r.get("bench26b"), ai_q4_70b=r.get("bench35b")
        )
    item["_bw"] = safe_float(r.get("bandwidth") or r.get("_bw"))
    return item

def lookup_igpu_score(igpu_model, cpu_name, pm_gpu_norm):
    if not igpu_model: return None
    cpu_short = re.sub(r"^(amd|intel|apple)\s+", "", cpu_name, flags=re.I).strip()
    for cand in [f"{igpu_model} {cpu_name}", f"Radeon {cpu_short}", f"Intel {cpu_short}", igpu_model]:
        k = norm_key(cand)
        if k in pm_gpu_norm: return int(pm_gpu_norm[k])
    return None
def calc_bandwidth(item):
    if item.get("_bw", 0) > 0: return item["_bw"]
    spd = parse_int(item.get("max_memory_speed")) or 0
    if spd <= 0: return 0.0
    if item["type"] == "GPU":
        bus = parse_int(item.get("bus_width")) or 0
        return round(bus * spd / 8000.0, 1) if bus > 0 else 0.0
    sk = (item.get("socket") or "").upper()
    ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "STR5", "STRX4"]) else 2)
    return round(ch * spd * 8 / 1000.0, 1)

def fill_ai_metrics(item):
    bw = calc_bandwidth(item)
    if bw <= 0: return
    eff = 0.80 if item["type"] == "GPU" else 0.65
    vram = item.get("vram") or 0
    specs = [("ai_q4_8b", 6.0, 6), ("ai_q4_14b", 8.0, 10), ("ai_q4_32b", 2.8, 20), ("ai_q4_70b", 2.2, 42)]
    for col, div_gb, min_v in specs:
        if item.get(col): continue
        warn = " (需分載RAM)" if (item["type"] == "GPU" and 0 < vram < min_v) else ""
        item[col] = f"{(bw * eff / div_gb):.1f} t/s{warn}"

def load_all_caches():
    cmap, gmap = {}, {}
    for fn in CPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                it = upgrade_record(r, "CPU")
                if norm_key(it["name"]): cmap[norm_key(it["name"])] = it
    for fn in GPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                it = upgrade_record(r, "GPU")
                if norm_key(it["name"]): gmap[norm_key(it["name"])] = it
    if os.path.exists(APPLE_CACHE):
        ap = json.load(open(APPLE_CACHE, "r", encoding="utf-8"))
        for r in ap.get("cpu", []):
            it = upgrade_record(r, "CPU")
            if norm_key(it["name"]): cmap[norm_key(it["name"])] = it
        for r in ap.get("gpu", []):
            it = upgrade_record(r, "GPU")
            if norm_key(it["name"]): gmap[norm_key(it["name"])] = it
    return cmap, gmap
def detect_brand(name):
    n = name.lower()
    if "apple" in n: return "Apple"
    if any(k in n for k in ["amd", "ryzen", "epyc", "threadripper", "radeon", "rx ", "instinct"]): return "AMD"
    if any(k in n for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b200"]): return "NVIDIA"
    if any(k in n for k in ["intel", "core ", "xeon", "pentium", "celeron", "arc "]): return "Intel"
    return "Other"

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    pm_gpu_norm = {norm_key(k): v for k, v in pm.get("gpu", {}).items()}
    cmap, gmap = load_all_caches()
    out, seen_c, seen_g = [], set(), set()

    for name, sc in pm.get("cpu", {}).items():
        clean = re.sub(r"\s+0\s*mhz\b", "", name, flags=re.I).strip()
        k = norm_key(clean); seen_c.add(k)
        it = cmap.get(k) or new_item(type="CPU", brand=detect_brand(clean), name=clean, source="PassMark", platform="個人電腦")
        it["cpu_score"] = int(sc) if sc else it.get("cpu_score")
        it["gpu_score"] = it.get("gpu_score") or lookup_igpu_score(it.get("igpu_model"), clean, pm_gpu_norm)
        fill_ai_metrics(it); out.append(it)
    for k, it in cmap.items():
        if k not in seen_c and it.get("name"):
            it["gpu_score"] = it.get("gpu_score") or lookup_igpu_score(it.get("igpu_model"), it["name"], pm_gpu_norm)
            fill_ai_metrics(it); out.append(it)

    for name, sc in pm.get("gpu", {}).items():
        k = norm_key(name); seen_g.add(k)
        it = gmap.get(k) or new_item(type="GPU", brand=detect_brand(name), name=name, source="PassMark", platform="個人電腦")
        it["cpu_score"], it["gpu_score"] = None, (int(sc) if sc else it.get("gpu_score"))
        fill_ai_metrics(it); out.append(it)
    for k, it in gmap.items():
        if k not in seen_g and it.get("name"):
            it["cpu_score"] = None; fill_ai_metrics(it); out.append(it)

    out.sort(key=lambda x: (x.get("cpu_score") or x.get("gpu_score") or 0), reverse=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA_35, extrasaction="ignore")
        w.writeheader(); w.writerows(out)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        clean_out = [{k: v for k, v in r.items() if k in SCHEMA_35} for r in out]
        json.dump(clean_out, f, ensure_ascii=False, indent=2)
    print(f"35 欄全原子化建庫完成: 共 {len(out)} 筆 (已輸出 data.csv 與 data.json)")

if __name__ == "__main__": run_build()
