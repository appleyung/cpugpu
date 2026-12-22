# ======== [1/4] 匯入 38 欄獨立架構、平台正規化與舊記錄升級 ========
import json, csv, re, os
from spec_utils import SCHEMA_38, new_item, norm_key, parse_int, parse_cap_gb, parse_mem_max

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
    if "boost_clock" in r and "platform" in r:
        item = new_item(**r)
        if item["type"] == "CPU" and item["vram"] and not item["max_ram"]:
            item["max_ram"], item["vram"] = item["vram"], None
    else:
        mt, ms = parse_mem_max(f"{r.get('memorytype','')} {r.get('memoryspeed','')}")
        cap = parse_cap_gb(r.get("vram") or r.get("maxmemory"))
        item = new_item(
            type=default_type, brand=r.get("brand") or "", name=r.get("name") or r.get("model") or "",
            source=r.get("source"), codename=r.get("codename"), cores=parse_int(r.get("cores")),
            threads=parse_int(r.get("threads")), boost_clock=r.get("boostclock"), base_clock=r.get("baseclock"),
            l1_cache=r.get("l1cache"), l2_cache=r.get("l2cache"), l3_cache=r.get("l3cache"),
            tdp=r.get("tdp"), socket=r.get("socket"), pcie=r.get("pcie"),
            vram=cap if default_type == "GPU" else None, max_ram=cap if default_type == "CPU" else None,
            memory_type=mt, max_memory_speed=ms
        )
    if item.get("igpu_model") and any(x in item["igpu_model"].lower() for x in ["discrete", "required", "none", "no graphics"]):
        item["igpu_model"], item["has_igpu"] = None, False
    item["platform"] = normalize_platform(item)
    bw_val = safe_float(r.get("bandwidth") or r.get("_bw"))
    if bw_val > 0 and not item.get("bandwidth"): item["bandwidth"] = f"{bw_val} GB/s"
    return item
# ======== [1/4] 38 欄升級結束 ========
# ======== [2/4] 獨立頻寬欄位 (bandwidth)、全世代記憶體與 AI Q4 計算 ========
def lookup_igpu_score(igpu_model, cpu_name, pm_gpu_norm):
    if not igpu_model: return None
    cpu_short = re.sub(r"^(amd|intel|apple)\s+", "", cpu_name, flags=re.I).strip()
    cpu_base = re.sub(r"\s+(dual\s+edition|x3d2?|pro)\b", "", cpu_short, flags=re.I).strip()
    for cand in [f"{igpu_model} {cpu_name}", f"Radeon {cpu_short}", f"Radeon {cpu_base}", f"Intel {cpu_short}", f"Intel {cpu_base}", igpu_model]:
        k = norm_key(cand)
        if k in pm_gpu_norm: return int(pm_gpu_norm[k])
    short_k = norm_key(cpu_base)
    if short_k:
        for k, sc in pm_gpu_norm.items():
            if short_k in k: return int(sc)
    m_series = re.search(r"\b(radeon\s+r[56789]|radeon\s+\d{3}m|uhd\s+graphics\s+\d{3}|iris\s+xe)\b", igpu_model, re.I)
    if m_series:
        cands = [sc for k, sc in pm_gpu_norm.items() if norm_key(m_series.group(1)) in k]
        if cands: return f"({sorted(cands)[len(cands) // 2]})"
    return None

def calc_bandwidth(item):
    if safe_float(item.get("bandwidth")) > 0: return safe_float(item["bandwidth"])
    nl, spd = (item.get("name") or "").lower(), parse_int(item.get("max_memory_speed")) or 0
    if item["type"] == "GPU":
        bus = parse_int(item.get("bus_width")) or 0
        bw = round(bus * spd / 8000.0, 1) if (spd > 0 and bus > 0) else (1792.0 if "5090" in nl else (1008.0 if ("4090" in nl or "5080" in nl) else (960.0 if "7900 xtx" in nl else 0.0)))
        if bw > 0: item["bandwidth"] = f"{bw} GB/s" if (spd > 0 and bus > 0) else f"({bw} GB/s)"
        return bw
    sk = (item.get("socket") or "").upper()
    if "apple m" in nl:
        item["memory_type"] = item.get("memory_type") or "(Unified Memory)"
        item["max_memory_speed"] = item.get("max_memory_speed") or ("(8533 MT/s)" if any(x in nl for x in ["m4", "m5"]) else ("(7500 MT/s)" if "m3" in nl else "(6400 MT/s)"))
        bw = 546.0 if ("m4 max" in nl or "m5 max" in nl) else (800.0 if "ultra" in nl else (400.0 if "max" in nl else (273.0 if "pro" in nl else 120.0)))
        item["bandwidth"] = f"({bw} GB/s)"; return bw
    if not sk and "epyc" in nl: sk = "SP5" if re.search(r"\b9\d{3}", nl) else "SP3"
    if not sk and "threadripper" in nl: sk = "STR5" if re.search(r"\b[79]\d{3}", nl) else "STRX4"
    if not spd:
        spd = 6000 if "SP5" in sk else (5200 if "STR5" in sk else (3200 if any(x in sk for x in ["SP3", "SP6", "STRX4"]) else (5600 if any(k in nl for k in ["ryzen 9 9", "ryzen 7 9", "ryzen 5 9", "core ultra 2"]) or any(x in sk for x in ["AM5", "1851"]) else (5200 if any(k in nl for k in ["ryzen 9 7", "ryzen 7 7", "ryzen 5 7", "i9-14", "i7-14", "i9-13", "i7-13"]) or "1700" in sk else (2400 if "FP4" in sk else (3200 if any(x in sk for x in ["AM4", "1200", "1151", "2066", "FM2"]) else (1866 if "AM3" in sk else (1600 if any(x in sk for x in ["1150", "1155", "1156", "2011", "1366"]) else (1333 if "775" in sk else (800 if any(x in sk for x in ["AM2", "SOCKET P"]) else 0))))))))))
    if spd <= 0: return 0.0
    ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "STR5", "STRX4"]) else (4 if any(x in sk for x in ["2066", "2011"]) else 2))
    if not item.get("max_memory_speed"): item["max_memory_speed"] = f"({spd} MT/s)"
    if not item.get("memory_type"): item["memory_type"] = "(DDR5 / DDR4)" if "1700" in sk else ("(DDR3 / DDR2)" if "775" in sk else ("(DDR5)" if spd >= 4800 else ("(DDR4)" if spd >= 2133 else ("(DDR3)" if spd >= 1066 else "(DDR2)"))))
    bw = round(ch * spd * 8 / 1000.0, 1); item["bandwidth"] = f"({bw} GB/s)"; return bw

def fill_ai_metrics(item):
    bw = calc_bandwidth(item)
    if bw <= 0: return
    eff, vram = (0.80 if item["type"] == "GPU" else 0.65), (item.get("vram") or 0)
    for col, div_gb, min_v in [("ai_q4_8b", 6.0, 6), ("ai_q4_14b", 8.0, 10), ("ai_q4_32b", 2.8, 20), ("ai_q4_70b", 2.2, 42)]:
        if not item.get(col): item[col] = f"({(bw * eff / div_gb):.1f} t/s{' 需分載RAM' if (item['type'] == 'GPU' and 0 < vram < min_v) else ''})"
# ======== [2/4] 獨立頻寬與 AI 指標結束 ========

# ======== [3/4] 名稱清洗、獨立 ISA 欄位寫入與插槽/OEM 繼承 ========
def clean_display_name(name):
    s = re.sub(r"\[.*?\]", " ", str(name)).replace("™", "").replace("®", "")
    s = re.sub(r"\s*@\s*\d+(?:\.\d+)?\s*[GM]Hz.*$", "", s, flags=re.I)
    s = re.sub(r"\b\d+(?:st|nd|rd|th)\s+Gen\b|\bAPU\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:\d{1,3}|Dual|Quad|Six|Eight|Ten|Twelve|Sixteen)[-\s]*Core(?:\s+Processor)?\b", "", s, flags=re.I)
    return " ".join(s.split())

def detect_brand(name):
    n = name.lower()
    if "apple" in n: return "Apple"
    if any(k in n for k in ["amd", "ryzen", "epyc", "threadripper", "radeon", "rx ", "instinct"]) or re.search(r"\ba(?:4|6|8|10|12)-\d{4}", n): return "AMD"
    if any(k in n for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b200", "n1x", "gb10", "grace"]): return "NVIDIA"
    return "Intel" if any(k in n for k in ["intel", "core ", "xeon", "pentium", "celeron", "arc "]) else "Other"

def detect_isa(item):
    blob = f"{item.get('brand','')} {item.get('name','')} {item.get('architecture','')}".lower()
    if any(k in blob for k in ["apple", "grace", "vera", "n1x", "gb10", "arm", "snapdragon", "cortex"]) or re.search(r"\bn1\b", blob): return "ARM64"
    if any(k in blob for k in ["pentium iii", "pentium 4", "athlon xp", "sempron", "x86-32"]): return "x86-32"
    return "x86-64" if item.get("type") == "CPU" else None

def inherit_oem_specs(oem_item, cmap):
    nl = oem_item["name"].lower()
    m_c = re.search(r"\b(\d{1,2})[-\s]*Core\b", oem_item["name"], re.I)
    if m_c and not oem_item.get("cores"): oem_item["cores"] = oem_item["threads"] = int(m_c.group(1))
    base_name = re.sub(r"\s*\([^)]*\)", "", oem_item["name"]).strip()
    parent = cmap.get(norm_key(base_name))
    if not parent:
        m_code = re.search(r"\b(m\d(?:\s+(?:pro|max|ultra))?|i[3579]-\d{4,5}[a-z0-9]*|ultra\s+[579]\s+\d{3}[a-z]*|ryzen\s+[3579]\s+\d{4}[a-z]*|a(?:4|6|8|10|12)-\d{4}[a-z]*|fx-\d{4}[a-z]*|(?:qx|q|e|t)\d{4})\b", base_name, re.I)
        if m_code: parent = next((v for k, v in cmap.items() if norm_key(m_code.group(1)) in k), None)
    if parent:
        for k in SCHEMA_38:
            if oem_item[k] in (None, False) and parent.get(k) not in (None, False) and k not in ("name", "source", "cpu_score", "gpu_score"):
                oem_item[k] = parent[k]
    if not oem_item.get("cores"):
        if re.search(r"\ba(?:8|10|12)-\d{4}", nl) or any(k in nl for k in ["quad-core", "core 2 quad"]) or re.search(r"\bq\d{4}\b", nl): oem_item["cores"] = oem_item["threads"] = 4
        elif re.search(r"\ba[46]-\d{4}", nl) or any(k in nl for k in ["dual-core", "core 2 duo"]) or re.search(r"\b[et]\d{4}\b", nl): oem_item["cores"] = oem_item["threads"] = 2
    if not oem_item.get("socket"):
        if re.search(r"\ba(?:4|6|8|10|12)-\d{4}m\b", nl): oem_item["socket"], oem_item["platform"] = "(FS1r2)", "移動平台"
        elif re.search(r"\ba(?:4|6|8|10|12)-[56789]\d{3}", nl): oem_item["socket"] = "(FM2+)"
        elif re.search(r"\bt\d{4}\b", nl): oem_item["socket"], oem_item["platform"] = "(Socket P)", "移動平台"
        elif any(k in nl for k in ["core 2", "pentium d", "celeron d"]) or re.search(r"\b(?:qx|q|e)\d{4}\b", nl): oem_item["socket"] = "(LGA 775)"
    if not oem_item.get("isa"): oem_item["isa"] = detect_isa(oem_item)
    if oem_item.get("platform") != "移動平台": oem_item["platform"] = normalize_platform(oem_item)
# ======== [3/4] 獨立 ISA 與繼承結束 ========


# ======== [4/4] 執行全量收錄與 38 欄獨立輸出建庫 ========
def load_base_caches():
    cmap, gmap = {}, {}
    for fn in CPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                it = upgrade_record(r, "CPU"); cmap[norm_key(it["name"])] = it
    for fn in GPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                it = upgrade_record(r, "GPU"); gmap[norm_key(it["name"])] = it
    if os.path.exists(APPLE_CACHE):
        for r in json.load(open(APPLE_CACHE, "r", encoding="utf-8")).get("cpu", []):
            it = upgrade_record(r, "CPU"); cmap[norm_key(it["name"])] = it
    return cmap, gmap

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    cmap, gmap = load_base_caches(); pm_cpu, pm_gpu, out = {}, {}, []
    for name, sc in pm.get("cpu", {}).items():
        if re.search(r"\[(dual|quad|octa)\s*cpu\]", name, re.I) or int(sc or 0) <= 0: continue
        cn = clean_display_name(name); k = norm_key(cn); pm_cpu[k] = max(pm_cpu.get(k, 0), int(sc))
        nb = norm_key(re.sub(r"^(amd|intel|apple)\s+", "", cn, flags=re.I))
        if nb: pm_cpu[nb] = max(pm_cpu.get(nb, 0), int(sc))
        if k not in cmap and nb not in cmap:
            oem = new_item(type="CPU", brand=detect_brand(cn), name=cn, source="PassMark", cpu_score=int(sc))
            inherit_oem_specs(oem, cmap); cmap[k] = oem
    for name, sc in pm.get("gpu", {}).items():
        if int(sc or 0) > 0: pm_gpu[norm_key(clean_display_name(name))] = max(pm_gpu.get(norm_key(clean_display_name(name)), 0), int(sc))
    for k, raw in cmap.items():
        if not k or not raw.get("name"): continue
        it = dict(raw); it["name"] = clean_display_name(it["name"])
        if not it.get("isa"): it["isa"] = detect_isa(it)
        nb = norm_key(re.sub(r"^(amd|intel|apple)\s+", "", it["name"], flags=re.I))
        it["cpu_score"] = pm_cpu.get(k) or pm_cpu.get(nb) or it.get("cpu_score")
        it["gpu_score"] = it.get("gpu_score") or lookup_igpu_score(it.get("igpu_model"), it["name"], pm_gpu)
        fill_ai_metrics(it); out.append(it)
    for k, raw in gmap.items():
        if not k or not raw.get("name"): continue
        it = dict(raw); it["name"] = clean_display_name(it["name"]); it["cpu_score"] = None
        if not it.get("isa"): it["isa"] = detect_isa(it)
        it["gpu_score"] = pm_gpu.get(k) or it.get("gpu_score"); fill_ai_metrics(it); out.append(it)
    out.sort(key=lambda x: max(safe_float(x.get("cpu_score")), safe_float(x.get("gpu_score"))), reverse=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA_38, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in r.items() if k in SCHEMA_38} for r in out], f, ensure_ascii=False, indent=2)
    print(f"38 欄全獨立原子建庫完成: CPU {len(cmap)} 筆 + GPU {len(gmap)} 筆 = 共 {len(out)} 筆")

if __name__ == "__main__": run_build()
# ======== [4/4] 腳本結束 ========
