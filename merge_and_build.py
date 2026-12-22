import json, csv, re, os
from spec_utils import SCHEMA_35, new_item, norm_key, parse_int, parse_mem_max

PASSMARK_FILE, OUTPUT_CSV, OUTPUT_JSON = "cache_passmark.json", "data.csv", "data.json"
CPU_CACHES = ["cache_cpu_amd.json", "cache_cpu_nvidia.json", "cache_cpu_intel.json"]
GPU_CACHES = ["cache_gpu_amd.json", "cache_gpu_nvidia.json", "cache_gpu_intel.json"]
APPLE_CACHE = "cache_apple.json"

def safe_float(s):
    m = re.search(r"\d+(?:\.\d+)?", str(s or ""))
    return float(m.group(0)) if m else 0.0

def normalize_platform(item):
    blob = f"{item.get('name','')} {item.get('series','')} {item.get('socket','')} {item.get('platform','')}".lower()
    if any(k in blob for k in ["epyc", "threadripper", "xeon", "instinct", "quadro", "rtx pro", "h100", "h200", "b100", "b200", "a100", "tesla", "grace", "vera", "str5", "strx4", "swrx8", "sp3", "sp5", "sp6", "4677", "4189", "2066", "伺服器", "工作站"]):
        return "伺服器及工作站"
    if "移動" in blob or any(k in blob for k in ["laptop", "mobile", "max-q", "apple m"]) or re.search(r"\b\d{4,5}(hx|hk|hs|h|p|u|v|y|m)\b", blob):
        return "移動平台"
    return "個人電腦"

def upgrade_record(r, default_type="CPU"):
    item = new_item(**r) if ("boost_clock" in r and "platform" in r) else new_item(
        type=default_type, brand=r.get("brand") or "", name=r.get("name") or r.get("model") or "",
        source=r.get("source"), codename=r.get("codename"), cores=parse_int(r.get("cores")),
        threads=parse_int(r.get("threads")), boost_clock=r.get("boostclock"), base_clock=r.get("baseclock"),
        l1_cache=r.get("l1cache"), l2_cache=r.get("l2cache"), l3_cache=r.get("l3cache"),
        tdp=r.get("tdp"), socket=r.get("socket"), pcie=r.get("pcie"),
        vram=parse_int(r.get("vram") or r.get("maxmemory")),
        memory_type=parse_mem_max(f"{r.get('memorytype','')} {r.get('memoryspeed','')}")[0],
        max_memory_speed=parse_mem_max(f"{r.get('memorytype','')} {r.get('memoryspeed','')}")[1]
    )
    if item.get("igpu_model") and any(x in item["igpu_model"].lower() for x in ["discrete", "required", "none", "no graphics"]):
        item["igpu_model"], item["has_igpu"] = None, False
    item["platform"] = normalize_platform(item)
    item["_bw"] = safe_float(r.get("bandwidth") or r.get("_bw"))
    return item

def lookup_igpu_score(igpu_model, cpu_name, pm_gpu_norm):
    if not igpu_model: return None
    cpu_short = re.sub(r"^(amd|intel|apple)\s+", "", cpu_name, flags=re.I).strip()
    cpu_base = re.sub(r"\s+(dual\s+edition|x3d2?)\b", "", cpu_short, flags=re.I).strip()
    cands = [
        f"{igpu_model} {cpu_name}", f"Radeon {cpu_short}", f"Radeon {cpu_base}",
        f"Intel {cpu_short}", f"Intel {cpu_base}", igpu_model
    ]
    for cand in cands:
        k = norm_key(cand)
        if k in pm_gpu_norm: return int(pm_gpu_norm[k])
    short_k = norm_key(cpu_base)
    if short_k:
        for k, sc in pm_gpu_norm.items():
            if short_k in k: return int(sc)
    return None


def calc_bandwidth(item):
    if item.get("_bw", 0) > 0: return item["_bw"]
    nl = (item.get("name") or "").lower()
    spd = parse_int(item.get("max_memory_speed")) or 0
    if item["type"] == "GPU":
        bus = parse_int(item.get("bus_width")) or 0
        if spd > 0 and bus > 0: return round(bus * spd / 8000.0, 1)
        if "5090" in nl: return 1792.0
        if "4090" in nl or "5080" in nl: return 1008.0
        if "7900 xtx" in nl: return 960.0
        return 0.0
    sk = (item.get("socket") or "").upper()
    if not spd:
        if "epyc" in nl or "sp5" in sk: spd, sk = 6000, "SP5"
        elif "threadripper" in nl or "str5" in sk: spd, sk = 5200, "STR5"
        elif any(k in nl for k in ["ryzen 9 9", "ryzen 7 9", "ryzen 5 9", "core ultra 2"]): spd = 5600
        elif any(k in nl for k in ["ryzen 9 7", "ryzen 7 7", "ryzen 5 7", "i9-14", "i7-14", "i9-13", "i7-13"]): spd = 5200
        elif "apple m" in nl: return 400.0 if "max" in nl else (800.0 if "ultra" in nl else 150.0)
    if spd <= 0: return 0.0
    ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "STR5", "STRX4"]) else 2)
    if not item.get("max_memory_speed"): item["max_memory_speed"] = f"{spd} MT/s"
    if not item.get("memory_type"): item["memory_type"] = "DDR5" if spd >= 4800 else "DDR4"
    return round(ch * spd * 8 / 1000.0, 1)

def fill_ai_metrics(item):
    bw = calc_bandwidth(item)
    item["_bw"] = bw
    if bw <= 0: return
    eff = 0.80 if item["type"] == "GPU" else 0.65
    vram = item.get("vram") or 0
    for col, div_gb, min_v in [("ai_q4_8b", 6.0, 6), ("ai_q4_14b", 8.0, 10), ("ai_q4_32b", 2.8, 20), ("ai_q4_70b", 2.2, 42)]:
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
    return cmap, gmap


def detect_brand(name):
    n = name.lower()
    if "apple" in n: return "Apple"
    if any(k in n for k in ["amd", "ryzen", "epyc", "threadripper", "radeon", "rx ", "instinct"]): return "AMD"
    if any(k in n for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b200"]): return "NVIDIA"
    if any(k in n for k in ["intel", "core ", "xeon", "pentium", "celeron", "arc "]): return "Intel"
    return "Other"

def clean_display_name(name):
    s = re.sub(r"\[.*?\]", " ", str(name)).replace("™", "").replace("®", "")
    s = re.sub(r"\b\d{1,3}[-\s]*Core\s+Processor\b", "", s, flags=re.I)
    return " ".join(s.split())

def build_pm_lookup(raw_dict, is_cpu=True):
    lut = {}
    for name, sc in raw_dict.items():
        if is_cpu and re.search(r"\[(dual|quad|octa)\s*cpu\]", name, re.I): continue
        k = norm_key(clean_display_name(name))
        if k and int(sc or 0) > 0:
            lut[k] = max(lut.get(k, 0), int(sc))
    return lut

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    pm_cpu = build_pm_lookup(pm.get("cpu", {}), is_cpu=True)
    pm_gpu = build_pm_lookup(pm.get("gpu", {}), is_cpu=False)
    cmap, gmap = load_all_caches()
    out, seen_c, seen_g = [], set(), set()

    for k, raw_it in cmap.items():
        if not k or k in seen_c or not raw_it.get("name"): continue
        seen_c.add(k); it = dict(raw_it)
        it["name"] = clean_display_name(it["name"])
        if not it.get("brand"): it["brand"] = detect_brand(it["name"])
        it["cpu_score"] = pm_cpu.get(k) or it.get("cpu_score")
        it["gpu_score"] = it.get("gpu_score") or lookup_igpu_score(it.get("igpu_model"), it["name"], pm_gpu)
        fill_ai_metrics(it); out.append(it)

    for k, raw_it in gmap.items():
        if not k or k in seen_g or not raw_it.get("name"): continue
        seen_g.add(k); it = dict(raw_it)
        it["name"] = clean_display_name(it["name"])
        if not it.get("brand"): it["brand"] = detect_brand(it["name"])
        it["cpu_score"] = None
        it["gpu_score"] = pm_gpu.get(k) or it.get("gpu_score")
        fill_ai_metrics(it); out.append(it)

    out.sort(key=lambda x: (x.get("cpu_score") or x.get("gpu_score") or 0), reverse=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA_35, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in r.items() if k in SCHEMA_35} for r in out], f, ensure_ascii=False, indent=2)
    print(f"純規格主導建庫完成: CPU {len(seen_c)} 筆 + GPU {len(seen_g)} 筆 = 共 {len(out)} 筆")

if __name__ == "__main__": run_build()

