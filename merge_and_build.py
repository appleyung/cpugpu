import json, csv, re, os

PASSMARK_FILE, SPECS_FILE, OUTPUT_CSV = "cache_passmark.json", "cache_specs.json", "data.csv"
CSV_HEADERS = [
    "名", "核心數與時脈", "架構平台 / 記憶體與頻寬", "代號",
    "PCIe通道數量", "L1 / L2 / L3 快取", "功耗", "CPU分",
    "顯核（時脈）", "顯核分數", "Gemma4 12B Q4 (t/s)",
    "Gemma4 26B-A4B Q4 (t/s)", "Qwen4 35B-A3B Q4 (t/s)"
]

def safe_float(s):
    m = re.search(r'\d+(?:\.\d+)?', str(s or ""))
    return float(m.group(0)) if m else 0.0

def norm(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s).lower().split("@")[0])
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "with", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def getv(row, keys):
    for k, v in row.items():
        if k and v is not None:
            ck = re.sub(r'[^a-z0-9]+', '', k.lower())
            if any(kw in ck for kw in keys):
                val = str(v).strip()
                if val and val.lower() not in ["na", "n/a", "none", "null", "-", "unknown"]:
                    return val
    return ""

def detect_brand_label(name):
    n = name.lower()
    if any(k in n for k in ["radeon", "rx ", "hd ", "r9 ", "r7 ", "vega", "instinct"]): return "amd顯卡"
    if any(k in n for k in ["arc ", "intel"]): return "intel顯卡"
    return "nvidia 顯卡"

def detect_platform_tag(name, raw_plat=""):
    txt = (name + " " + raw_plat).lower()
    if any(k in txt for k in ["epyc", "xeon", "threadripper", "instinct", "h100", "h200", "b200", "a100", "v100", "quadro", "tesla", "server", "workstation"]): return "伺服器"
    if any(k in txt for k in ["laptop", "mobile", "max-q", "apple m"]) or re.search(r'\d{4,5}(hx|hs|h|u|p)\b', txt): return "移動平台"
    return "個人電腦"
def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    sp_all = json.load(open(SPECS_FILE, "r", encoding="utf-8")) if os.path.exists(SPECS_FILE) else {"cpu": [], "gpu": []}
    cmap = {norm(getv(r, ["cpuname", "name", "model"])): r for r in sp_all.get("cpu", []) if getv(r, ["cpuname", "name", "model"])}
    gmap = {norm(getv(r, ["name", "gpu", "model"])): r for r in sp_all.get("gpu", []) if getv(r, ["name", "gpu", "model"])}

    gout, cout = [], []
    for name, score in pm.get("gpu", {}).items():
        sp = gmap.get(norm(name), {})
        plat = detect_platform_tag(name, getv(sp, ["platform", "segment"]))
        brand = detect_brand_label(name)
        arch = getv(sp, ["codename", "architecture", "microarchitecture"]) or "獨立顯卡架構"
        pcie = getv(sp, ["pcie", "businterface", "interface"]) or "PCIe x16"
        plug = getv(sp, ["powerconnector", "plug", "connectors"]) or "標準供電"
        tier = getv(sp, ["tier", "category", "market"]) or "獨立顯示卡"
        cclk = getv(sp, ["shaders", "cores", "clock", "boostclock"]) or "依晶片規格"
        tdp_v = safe_float(getv(sp, ["tdp", "power", "boardpower"]))
        tdp = f"{int(tdp_v)}W" if tdp_v > 0 else "-"
        vram = safe_float(getv(sp, ["memorysize", "vram", "memory"]))
        bw = safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
        if bw <= 0 and vram > 0: bw = vram * 32.0
        mem_type = getv(sp, ["memorytype", "memtype"]) or "VRAM"
        mem = f"{plat} | {int(vram)}GB {mem_type}\n{int(bw)} GB/s" if vram > 0 else f"{plat} | 依外部規格庫\n-"
        v12, v26, v35 = (bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2) if bw > 0 else (0, 0, 0)
        s12 = f"{v12:.1f} t/s" + ("" if vram >= 8 or vram == 0 else " (VRAM不足需分載RAM)") if bw > 0 else "-"
        s26 = f"{v26:.1f} t/s" + ("" if vram >= 16 or vram == 0 else " (VRAM不足需分載RAM)") if bw > 0 else "-"
        s35 = f"{v35:.1f} t/s" + ("" if vram >= 24 or vram == 0 else " (VRAM不足需分載RAM)") if bw > 0 else "-"
        gout.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), s12, s26, s35]))

    for name, score in pm.get("cpu", {}).items():
        clean_name = re.sub(r'\s+0\s*mhz\b', '', name, flags=re.I).strip()
        sp = cmap.get(norm(clean_name), {})
        plat = detect_platform_tag(clean_name, getv(sp, ["platform", "segment"]))
        socket = getv(sp, ["socket", "package"]) or "依外部規格庫"
        arch = getv(sp, ["codename", "microarchitecture", "architecture"]) or "依外部規格庫"
        pcie = getv(sp, ["pcie", "pcielanes"]) or "-"
        cn, tn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores"])), re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads"]))
        if not cn and re.search(r'(\d+)\s*core\b', clean_name.lower()): cn = re.search(r'(\d+)\s*core\b', clean_name.lower()).group(1)
        bclk, mclk = getv(sp, ["baseclock", "clock"]), getv(sp, ["boostclock", "turboclock"])
        c_str = f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "-")
        k_str = f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "-")
        l2, l3 = getv(sp, ["l2cache", "l2"]) or "-", getv(sp, ["l3cache", "l3", "cache"]) or "-"
        tdp_v = safe_float(getv(sp, ["tdp", "power"]))
        tdp = f"{int(tdp_v)}W" if tdp_v > 0 else "-"
        bw = safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
        if bw <= 0:
            n_low = clean_name.lower()
            bw = 800.0 if "ultra" in n_low else (546.0 if "max" in n_low else (384.0 if "epyc" in n_low else (307.2 if "xeon" in n_low else (256.0 if ("threadripper" in n_low or "ai max" in n_low) else (83.2 if re.search(r'(7|8|9)\d{3}|ultra', n_low) else 51.2)))))
        mem = f"{plat} | {socket}\n{bw:.1f} GB/s"
        igpu = getv(sp, ["igpu", "graphics", "integratedgraphics"])
        if not igpu:
            n_low = clean_name.lower()
            igpu = "Radeon 8060S / 8050S" if "ai max" in n_low else ("Radeon 890M / 880M" if "ai 9" in n_low else ("無" if (n_low.split()[-1].endswith("f") or any(x in n_low for x in ["epyc", "xeon", "threadripper", "fx-"])) else "內置顯示核心"))
        iscore = int(safe_float(getv(sp, ["igpuscore", "g3d"])))
        s12, s26, s35 = f"{(bw*0.65/8.0):.1f} t/s", f"{(bw*0.65/2.8):.1f} t/s", f"{(bw*0.65/2.2):.1f} t/s"
        cout.append((int(score), [clean_name, f"{c_str}\n{k_str}", mem, arch, pcie, f"L1 依核心\nL2: {l2}\nL3: {l3}", tdp, str(score), igpu, str(iscore), s12, s26, s35]))

    gout.sort(key=lambda x: x[0]); cout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(CSV_HEADERS)
        for _, r in gout + cout: w.writerow(r)
    print(f"純數據建庫完成：GPU {len(gout)} 筆 + CPU {len(cout)} 筆")

run_build()
