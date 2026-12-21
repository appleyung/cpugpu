import json, csv, re, os

PASSMARK_FILE, OUTPUT_CSV = "cache_passmark.json", "data.csv"
CPU_CACHES = ["cache_cpu_amd.json", "cache_cpu_nvidia.json", "cache_cpu_intel.json"]
GPU_CACHES = ["cache_gpu_amd.json", "cache_gpu_nvidia.json", "cache_gpu_intel.json"]
APPLE_CACHE = "cache_apple.json"

CSV_HEADERS = [
    "名", "分類", "品牌", "核心數與時脈", "晶片模組 (CCD / Tile)",
    "架構平台 / 插槽與供電", "顯存與記憶體頻寬", "代號", "PCIe通道數量",
    "L1 / L2 / L3 快取", "功耗", "CPU分", "顯核（時脈）", "顯核分數",
    "Gemma4 12B Q4 (t/s)", "Qwen3.5 9B Q4 (t/s)", "Gemma4 26B-A4B Q4 (t/s)",
    "Qwen4 35B-A3B Q4 (t/s)", "資料來源"
]

def safe_float(s):
    m = re.search(r'\d+(?:\.\d+)?', str(s or ""))
    return float(m.group(0)) if m else 0.0

def norm(s):
    x = re.sub(r'\[.*?\]', ' ', str(s).lower().split("@")[0])
    x = re.sub(r'\s+0\s*mhz\b', '', x)
    x = re.sub(r'\bwith\s+radeon.*$', '', x)
    x = re.sub(r'\b\d+\s*core\b', '', x)
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "graphics", "apu", "cpu", "gpu", "arm", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def getv(row, keys):
    if not isinstance(row, dict): return ""
    for kw in keys:
        for k, v in row.items():
            if k and v is not None:
                ck = re.sub(r'[^a-z0-9]+', '', str(k).lower())
                if kw == ck or kw in ck:
                    val = str(v).strip()
                    if val and val.lower() not in ["na", "n/a", "none", "null", "-", "unknown"]:
                        return val
    return ""

def lookup_igpu_score(igpu_str, cpu_name, pm_gpu_norm):
    if not igpu_str or igpu_str in ["-", "無"]: return 0
    base = re.sub(r'\(.*?\)', '', igpu_str).strip()
    cpu_short = re.sub(r'^(amd|intel)\s+', '', cpu_name, flags=re.I).strip()
    for cand in [f"{base} {cpu_name}", f"Radeon {cpu_short}", f"Intel {cpu_short}", base]:
        k = norm(cand)
        if k in pm_gpu_norm: return int(pm_gpu_norm[k])
    for k, sc in pm_gpu_norm.items():
        if norm(cpu_short) and norm(cpu_short) in k: return int(sc)
    return 0
def detect_brand(name):
    n = name.lower()
    if any(k in n for k in ["apple", "arm "]): return "Apple"
    if any(k in n for k in ["amd", "ryzen", "epyc", "threadripper", "radeon", "rx ", "vega", "instinct", "athlon", "phenom", "fx-"]): return "AMD"
    if any(k in n for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b200", "a100"]): return "NVIDIA"
    if any(k in n for k in ["intel", "core ", "xeon", "pentium", "celeron", "arc "]): return "Intel"
    return "Other"

def detect_platform_tag(name, raw_plat=""):
    txt = (name + " " + raw_plat).lower()
    if any(k in txt for k in ["epyc", "xeon", "threadripper", "instinct", "h100", "h200", "b200", "a100", "v100", "quadro", "tesla", "server", "workstation"]): return "伺服器"
    if any(k in txt for k in ["laptop", "mobile", "max-q", "apple m"]) or re.search(r'\d{4,5}(hx|hs|h|u|p)\b', txt): return "移動平台"
    return "個人電腦"

def fmt_clock(val):
    v = str(val or "").strip()
    if not v or any(u in v.lower() for u in ["ghz", "mhz"]): return v
    num = safe_float(v)
    return f"{num/1000.0:.2f} GHz" if num > 100 else (f"{num:.2f} GHz" if num > 0 else v)

def fmt_ai(bench_val, bw, eff, div_gb, vram=0, min_vram=0):
    b = safe_float(bench_val)
    if b > 0: return f"{b:.1f} t/s (實測)"
    if bw <= 0: return "-"
    warn = " (VRAM不足需分載RAM)" if (0 < vram < min_vram) else ""
    return f"{(bw * eff / div_gb):.1f} t/s (計算){warn}"

def load_all_caches():
    cmap, gmap = {}, {}
    for fn in CPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                k = norm(getv(r, ["name", "cpuname", "model"]))
                if k: cmap[k] = r
    for fn in GPU_CACHES:
        if os.path.exists(fn):
            for r in json.load(open(fn, "r", encoding="utf-8")):
                k = norm(getv(r, ["name", "gpu", "model"]))
                if k: gmap[k] = r
    if os.path.exists(APPLE_CACHE):
        ap = json.load(open(APPLE_CACHE, "r", encoding="utf-8"))
        for r in ap.get("cpu", []):
            if norm(getv(r, ["name"])): cmap[norm(getv(r, ["name"]))] = r
        for r in ap.get("gpu", []):
            if norm(getv(r, ["name"])): gmap[norm(getv(r, ["name"]))] = r
    return cmap, gmap
def build_gpu_row(name, score, sp):
    brand, plat = detect_brand(name), detect_platform_tag(name, getv(sp, ["platform", "segment"]))
    arch, pcie = getv(sp, ["codename", "architecture"]) or "-", getv(sp, ["pcie", "businterface"]) or "-"
    plug, tier = getv(sp, ["powerconnector", "plug"]) or "-", getv(sp, ["tier", "category"]) or "獨立顯示卡"
    cclk = getv(sp, ["shaders", "cores", "clock", "boostclock"]) or "-"
    tdp = f"{int(safe_float(getv(sp, ['tdp', 'power', 'boardpower'])))}W" if safe_float(getv(sp, ["tdp", "power", "boardpower"])) > 0 else "-"
    vram, bw = safe_float(getv(sp, ["memorysize", "vram", "memory"])), safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
    vram_str = f"{int(vram)}GB {getv(sp, ['memorytype', 'memtype'])}".strip() if vram > 0 else "-"
    mem_bw = f"{vram_str}\n{bw:.1f} GB/s" if bw > 0 else f"{vram_str}\n-"
    s12, s09 = fmt_ai(getv(sp, ["bench12b"]), bw, 0.80, 8.0, vram, 8), fmt_ai(getv(sp, ["bench9b"]), bw, 0.80, 6.0, vram, 6)
    s26, s35 = fmt_ai(getv(sp, ["bench26b"]), bw, 0.80, 2.8, vram, 16), fmt_ai(getv(sp, ["bench35b"]), bw, 0.80, 2.2, vram, 24)
    return (int(score), [name, "GPU", brand, tier, "-", f"{plat} | {plug}", mem_bw, arch, pcie, "-", tdp, "-", cclk, str(score), s12, s09, s26, s35, getv(sp, ["source"]) or "PassMark"])

def build_cpu_row(clean_name, score, sp, pm_gpu_norm):
    brand, plat = detect_brand(clean_name), detect_platform_tag(clean_name, getv(sp, ["platform", "segment"]))
    socket, arch = getv(sp, ["socket", "package"]) or "-", getv(sp, ["codename", "microarchitecture"]) or "-"
    pcie = getv(sp, ["pcie", "pcielanes"]) or "-"
    cn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores"])) or (re.search(r'(\d+)\s*core\b', clean_name.lower()).group(1) if re.search(r'(\d+)\s*core\b', clean_name.lower()) else "")
    tn = re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads"]))
    c_str = f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "-")
    bclk, mclk = fmt_clock(getv(sp, ["baseclock", "clock"])), fmt_clock(getv(sp, ["boostclock", "turboclock"]))
    k_str = f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "-")
    ccd, tile = getv(sp, ["ccd", "ccds"]), getv(sp, ["tile"])
    mod_arch = f"{ccd} CCD" if ccd else (tile if tile else "-")
    l1, l2, l3 = getv(sp, ["l1cache", "l1"]), getv(sp, ["l2cache", "l2"]) or "-", getv(sp, ["l3cache", "l3", "cache"]) or "-"
    cache_str = " | ".join(([f"L1: {l1}"] if l1 else []) + [f"L2: {l2}", f"L3: {l3}"])
    tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W" if safe_float(getv(sp, ["tdp", "power"])) > 0 else "-"
    max_m, m_type, m_spd, bw = getv(sp, ["maxmemory"]), getv(sp, ["memorytype"]), getv(sp, ["memoryspeed"]), safe_float(getv(sp, ["bandwidth"]))
    ram_top = " ".join([p for p in [f"最大 {max_m}" if max_m else "", m_type, f"({m_spd})" if m_spd else ""] if p])
    mem_bw = f"{ram_top}\n{bw:.1f} GB/s" if (ram_top and bw > 0) else (f"{bw:.1f} GB/s" if bw > 0 else (ram_top or "-"))
    igpu = getv(sp, ["igpu", "graphics"]) or "-"
    iscore = int(safe_float(getv(sp, ["igpuscore", "g3d"]))) or lookup_igpu_score(igpu, clean_name, pm_gpu_norm)
    s12, s09 = fmt_ai(getv(sp, ["bench12b"]), bw, 0.65, 8.0), fmt_ai(getv(sp, ["bench9b"]), bw, 0.65, 6.0)
    s26, s35 = fmt_ai(getv(sp, ["bench26b"]), bw, 0.65, 2.8), fmt_ai(getv(sp, ["bench35b"]), bw, 0.65, 2.2)
    return (int(score), [clean_name, "CPU", brand, f"{c_str}\n{k_str}", mod_arch, f"{plat} | {socket}", mem_bw, arch, pcie, cache_str, tdp, str(score), igpu, str(iscore), s12, s09, s26, s35, getv(sp, ["source"]) or "PassMark"])

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    pm_gpu_norm = {norm(k): v for k, v in pm.get("gpu", {}).items() if norm(k)}
    cmap, gmap = load_all_caches()
    gout, cout, seen_g, seen_c = [], [], set(), set()
    for name, score in pm.get("gpu", {}).items():
        k = norm(name); seen_g.add(k); gout.append(build_gpu_row(name, score, gmap.get(k, {})))
    for k, sp in gmap.items():
        if k not in seen_g and getv(sp, ["name"]): gout.append(build_gpu_row(getv(sp, ["name"]), 0, sp))
    for name, score in pm.get("cpu", {}).items():
        clean = re.sub(r'\s+0\s*mhz\b', '', name, flags=re.I).strip()
        k = norm(clean); seen_c.add(k); cout.append(build_cpu_row(clean, score, cmap.get(k, {}), pm_gpu_norm))
    for k, sp in cmap.items():
        if k not in seen_c and getv(sp, ["name"]): cout.append(build_cpu_row(getv(sp, ["name"]), 0, sp, pm_gpu_norm))
    gout.sort(key=lambda x: x[0]); cout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(CSV_HEADERS)
        for _, r in gout + cout: w.writerow(r)
    print(f"雙向聯集19欄建庫完成：GPU {len(gout)} 筆 + CPU {len(cout)} 筆")

if __name__ == "__main__": run_build()
