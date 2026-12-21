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
            if any(kw in ck for kw in keys) and str(v).strip().lower() not in ["", "na", "n/a", "none", "null", "-"]:
                return str(v).strip()
    return ""

def cpu_meta(name):
    n = name.lower()
    is_mob = any(x in n for x in ["hx", "hs", "h ", "u ", "p ", "m ", "mobile", "laptop"]) or bool(re.search(r'\d{4,5}[hu]\b', n))
    plat = "移動平台" if is_mob else "個人電腦"
    if "apple" in n or "arm " in n:
        bw, tag, tdp, ig, sc = (800.0, "Apple M Ultra", "120W", "Apple Ultra GPU", 35000) if "ultra" in n else ((546.0, "Apple M Max", "60W", "Apple Max GPU", 22000) if "max" in n else ((273.0, "Apple M Pro", "35W", "Apple Pro GPU", 13000) if "pro" in n else (120.0, "Apple M", "22W", "Apple GPU", 8500)))
        return "統一記憶體匯流排", f"{plat} | Apple Silicon\n{bw} GB/s", tag, tdp, ig, sc, bw
    if "epyc" in n: return "128總/128可用 (PCIe 5.0)", "伺服器 | Socket SP5/SP3\n384 GB/s", "EPYC (Zen)", "300W", "無", 0, 384.0
    if "xeon" in n: return "80總/80可用 (PCIe 5.0)", "伺服器 | Socket LGA4677\n307.2 GB/s", "Xeon", "225W", "無", 0, 307.2
    if "threadripper" in n: return "128總/120可用 (PCIe 5.0)", "工作站 | Socket sTR5/sTRX4\n256 GB/s", "Threadripper", "280W", "無", 0, 256.0
    if "ryzen" in n:
        has_g = is_mob or (any(k in n for k in ["g", "ge", "ai", "7000", "8000", "9000"]) and not n.split()[-1].endswith("f"))
        ig, isc = ("Radeon 內顯", 2800) if has_g else ("無", 0)
        if re.search(r'ryzen\s+\d\s+[789]\d{3}', n): return "28總/24可用 (PCIe 5.0)", f"{plat} | Socket AM5\n83.2 GB/s", "Zen 4 / Zen 5", "65W–170W", ig, isc, 83.2
        return "24總/20可用 (PCIe 4.0)", f"{plat} | Socket AM4\n51.2 GB/s", "Zen / Zen 2 / Zen 3", "65W–105W", ig, isc, 51.2
    if "fx-" in n or "fx " in n: return "16總/16可用 (PCIe 2.0)", "個人電腦 | Socket AM3+\n29.8 GB/s", "Piledriver / Bulldozer", "125W", "無", 0, 29.8
    if "phenom" in n: return "16總/16可用 (PCIe 2.0)", "個人電腦 | Socket AM3/AM2+\n21.3 GB/s", "K10 Stars", "95W", "無", 0, 21.3
    if any(k in n for k in ["a10-", "a8-", "a6-", "a4-", "athlon"]):
        sk = "Socket AM4" if any(k in n for k in ["3000g", "200ge", "220ge"]) else "Socket FM2+"
        return "16總/16可用 (PCIe 3.0)", f"{plat} | {sk}\n34.1 GB/s", "Kaveri / Zen", "65W", "Radeon 內顯", 850, 34.1
    if "core ultra" in n:
        sk = "BGA 筆電封裝" if is_mob else "Socket LGA1851"
        return "24總/20可用 (PCIe 5.0)", f"{plat} | {sk}\n102.4 GB/s", "Arrow / Meteor Lake", "28W–125W", "Intel Arc 內顯", 3200, 102.4
    if "core" in n:
        no_ig = n.split()[-1].endswith("f") or n.split()[-1].endswith("kf")
        ig, isc = ("無", 0) if no_ig else ("Intel UHD / Iris 內顯", 1500)
        m = re.search(r'i[3579]-(\d{2})', n)
        gen = int(m.group(1)) if m else 10
        sk, arch, bw = (("BGA 筆電封裝" if is_mob else "Socket LGA1700"), "Alder / Raptor Lake", 76.8) if gen >= 12 else ((("BGA 筆電封裝" if is_mob else "Socket LGA1200"), "Comet / Rocket Lake", 46.9) if gen >= 10 else ((("BGA 筆電封裝" if is_mob else "Socket LGA1151"), "Skylake / Coffee Lake", 38.4) if gen >= 6 else (("BGA 筆電封裝" if is_mob else "Socket LGA1150/1155"), "Sandy / Haswell", 25.6)))
        return "20總/16可用 (PCIe 4.0/5.0)", f"{plat} | {sk}\n{bw} GB/s", arch, "65W–125W", ig, isc, bw
    return "16總/16可用 (PCIe 3.0)", f"{plat} | 標準插槽\n32.0 GB/s", "x86 經典架構", "65W", "基礎內顯", 400, 32.0

def gpu_series_meta(name):
    n = name.lower()
    plat = "移動平台" if any(x in n for x in ["laptop", "mobile", "max-q"]) else "個人電腦"
    brand = "amd顯卡" if any(k in n for k in ["radeon", "rx ", "hd ", "r9 ", "r7 ", "vega", "instinct"]) else ("intel顯卡" if any(k in n for k in ["arc ", "intel"]) else "nvidia 顯卡")
    if any(k in n for k in ["h100", "h200", "b200", "a100", "v100", "l40", "instinct", "mi300", "tesla"]): return "PCIE 5.0 x16", "伺服器 | 80GB HBM3\n2039 GB/s", "資料中心架構", brand, "OAM/16pin", "400W", "Server AI卡", "Tensor核心", 80, 2039.0
    arch = "Blackwell" if "rtx 50" in n else ("Ada Lovelace" if "rtx 40" in n else ("Ampere" if "rtx 30" in n else ("Turing" if any(k in n for k in ["rtx 20", "gtx 16"]) else ("Pascal" if "gtx 10" in n else ("RDNA 4" if "rx 90" in n else ("RDNA 3" if "rx 7" in n else ("RDNA 2" if "rx 6" in n else ("GCN" if "hd 7" in n else ("Battlemage" if "arc b" in n else ("Alchemist" if "arc a" in n else "獨立顯卡架構"))))))))))
    pcie = "PCIE 5.0 x16" if any(k in n for k in ["rtx 50", "rx 90"]) else ("PCIE 3.0 x16" if any(k in n for k in ["gtx 1", "hd 7", "rx 5"]) else "PCIE 4.0 x16")
    return pcie, f"{plat} | 依型號規格\n256 GB/s", arch, brand, "標準供電", "180W", "獨立顯示卡", "依晶片規格", 8, 256.0

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    sp_all = json.load(open(SPECS_FILE, "r", encoding="utf-8")) if os.path.exists(SPECS_FILE) else {"cpu": [], "gpu": []}
    cmap = {norm(getv(r, ["cpuname", "name", "model"])): r for r in sp_all.get("cpu", []) if getv(r, ["cpuname", "name", "model"])}
    gmap = {norm(getv(r, ["name", "gpu", "model"])): r for r in sp_all.get("gpu", []) if getv(r, ["name", "gpu", "model"])}
    gout, cout = [], []
    for name, score in pm.get("gpu", {}).items():
        if any(w in name.lower() for w in ["core i", "core ultra", "core 3", "core 5", "core 7", "ryzen", "xeon", "epyc", "threadripper", "pentium", "celeron", "athlon", "phenom", "fx-", "processor", "apple m"]): continue
        sp = gmap.get(norm(name), {})
        pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw = gpu_series_meta(name)
        if getv(sp, ["codename", "architecture"]): arch = getv(sp, ["codename", "architecture"])
        v_val, b_val = safe_float(getv(sp, ["memorysize", "vram", "memory"])), safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
        if v_val > 0:
            vram, bw = v_val, (b_val if b_val > 0 else v_val * 32.0)
            mem = f"{mem.split(' | ')[0]} | {int(vram)}GB VRAM\n{int(bw)} GB/s"
        if safe_float(getv(sp, ["tdp", "power"])) > 0: tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W"
        v12, v26, v35 = bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2
        gout.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), f"{v12:.1f} t/s" + ("" if vram >= 8 else " (VRAM不足需分載RAM)"), f"{v26:.1f} t/s" + ("" if vram >= 16 else " (VRAM不足需分載RAM)"), f"{v35:.1f} t/s" + ("" if vram >= 24 else " (VRAM不足需分載RAM)")]))
    for name, score in pm.get("cpu", {}).items():
        nk = norm(name); sp = cmap.get(nk, {}); pcie, mem, arch, tdp, igpu, iscore, bw = cpu_meta(name)
        cn, tn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores"])), re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads"]))
        if not cn and re.search(r'(\d+)\s*core\b', name.lower()): cn = re.search(r'(\d+)\s*core\b', name.lower()).group(1)
        if "apple" in name.lower(): tn = cn
        bclk, mclk = getv(sp, ["baseclock", "clock"]), getv(sp, ["boostclock", "turboclock"])
        clean_name = re.sub(r'\s+0\s*mhz\b', '', name, flags=re.I).strip()
        c_str, k_str = (f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "多核心")), (f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "動態加速"))
        l2, l3 = getv(sp, ["l2cache", "l2"]) or "依架構", getv(sp, ["l3cache", "l3", "cache"]) or "依型號"
        if getv(sp, ["codename", "microarchitecture", "architecture"]): arch = getv(sp, ["codename", "microarchitecture", "architecture"])
        if safe_float(getv(sp, ["tdp", "power"])) > 0: tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W"
        cout.append((int(score), [clean_name, f"{c_str}\n{k_str}", mem, arch, pcie, f"L1 依核心\nL2: {l2}\nL3: {l3}", tdp, str(score), igpu, str(iscore), f"{(bw*0.65/8.0):.1f} t/s", f"{(bw*0.65/2.8):.1f} t/s", f"{(bw*0.65/2.2):.1f} t/s"]))
    gout.sort(key=lambda x: x[0]); cout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(CSV_HEADERS)
        for _, r in gout + cout: w.writerow(r)
    print(f"建庫完成：GPU {len(gout)} 筆 + CPU {len(cout)} 筆")

run_build()
