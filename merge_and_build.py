import json
import csv
import re
import os

PASSMARK_FILE = "cache_passmark.json"
SPECS_FILE = "cache_specs.json"
OUTPUT_CSV = "data.csv"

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
    x = str(s).lower()
    for w in ["amd ", "intel ", "nvidia ", "geforce ", "radeon ", "(r)", "(tm)", "cpu", "gpu"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def getv(row, keys):
    for k, v in row.items():
        if not k or v is None:
            continue
        ck = k.lower().replace(" ", "").replace("_", "")
        for kw in keys:
            if kw in ck:
                val = str(v).strip()
                if val and val.lower() not in ["na", "n/a", "none", "null", "-"]:
                    return val
    return ""
def cpu_meta(name):
    n = name.lower()
    if "threadripper" in n:
        return "128總/120可用 (PCIe 4.0/5.0)", "工作站多通道\n256 GB/s", "Threadripper", "280W", "無", 0, 256.0
    if "epyc" in n:
        return "128總/128可用 (PCIe 4.0/5.0)", "伺服器多通道\n384 GB/s", "EPYC", "300W", "無", 0, 384.0
    if "ryzen ai max" in n:
        return "16總/16可用 (PCIe 4.0)", "APU高頻寬\n256 GB/s", "Zen 5", "55W", "Radeon 8060S", 9000, 256.0
    if "ryzen" in n:
        return "24總/20可用 (PCIe 4.0/5.0)", "桌上型/行動平台\n76.8 GB/s", "Ryzen", "65W–105W", "Radeon/無", 600, 76.8
    if "core ultra" in n:
        return "20總/20可用 (PCIe 5.0)", "Tile模組\n119.5 GB/s", "Core Ultra", "28W–65W", "Intel Arc", 2600, 119.5
    if "xeon" in n:
        return "80總/80可用 (PCIe 5.0)", "工作站/伺服器\n307.2 GB/s", "Xeon", "225W", "無", 0, 307.2
    if "apple m" in n:
        bw = 400.0 if "max" in n else (200.0 if "pro" in n else 120.0)
        return "統一記憶體匯流排", f"Apple Silicon\n{bw} GB/s", "Apple M", "25W", "Apple GPU", 8500, bw
    return "20總/16可用 (PCIe 4.0)", "標準平台\n64 GB/s", "x86架構", "65W", "基礎內顯/無", 500, 64.0

def gpu_meta(name):
    n = name.lower()
    brand = "nvidia 顯卡"
    if any(k in n for k in ["radeon", "rx ", "instinct", "vega"]):
        brand = "amd顯卡"
    elif any(k in n for k in ["arc ", "intel"]):
        brand = "intel顯卡"
    if "5090" in n:
        return "PCIE 5.0 x16", "32GB GDDR7\n1792 GB/s", "Blackwell", brand, "1x 16pin", "575W", "家用旗艦", "21760核\n2407mhz", 32, 1792.0
    if "5080" in n:
        return "PCIE 5.0 x16", "16GB GDDR7\n960 GB/s", "Blackwell", brand, "1x 16pin", "360W", "家用高階", "10752核\n2617mhz", 16, 960.0
    if "4090" in n and "laptop" not in n:
        return "PCIE 4.0 x16", "24GB GDDR6X\n1008 GB/s", "Ada Lovelace", brand, "1x 16pin", "450W", "家用旗艦", "16384核\n2520mhz", 24, 1008.0
    if "4080" in n and "laptop" not in n:
        return "PCIE 4.0 x16", "16GB GDDR6X\n717 GB/s", "Ada Lovelace", brand, "1x 16pin", "320W", "家用高階", "9728核\n2505mhz", 16, 717.0
    if "4070" in n and "laptop" not in n:
        return "PCIE 4.0 x16", "12GB GDDR6X\n504 GB/s", "Ada Lovelace", brand, "1x 8pin", "200W", "家用中階", "5888核\n2475mhz", 12, 504.0
    if "4060" in n and "laptop" not in n:
        return "PCIE 4.0 x8", "8GB GDDR6\n272 GB/s", "Ada Lovelace", brand, "1x 8pin", "115W", "家用主流", "3072核\n2460mhz", 8, 272.0
    if "7900" in n:
        return "PCIE 4.0 x16", "24GB GDDR6\n960 GB/s", "RDNA 3", brand, "2x 8pin", "355W", "家用旗艦", "6144核\n2500mhz", 24, 960.0
    if "h100" in n or "a100" in n:
        return "PCIE 5.0 x16", "80GB HBM3\n2039 GB/s", "DataCenter", brand, "OAM模組", "400W", "Server AI卡", "Tensor核心\n1980mhz", 80, 2039.0
    return "PCIE 4.0 x16", "8GB GDDR6\n256 GB/s", "標準架構", brand, "1x 8pin", "150W", "家用主流", "標準核心\n1800mhz", 8, 256.0
def run_build():
    pm = {"cpu": {}, "gpu": {}}
    if os.path.exists(PASSMARK_FILE):
        with open(PASSMARK_FILE, "r", encoding="utf-8") as f:
            pm = json.load(f)

    sp_all = {"cpu": list(), "gpu": list()}
    if os.path.exists(SPECS_FILE):
        with open(SPECS_FILE, "r", encoding="utf-8") as f:
            sp_all = json.load(f)

    cmap = {}
    for r in sp_all.get("cpu", list()):
        k = getv(r, ["cpuname", "name", "model"])
        if k:
            cmap[norm(k)] = r

    gmap = {}
    for r in sp_all.get("gpu", list()):
        k = getv(r, ["name", "gpu", "model"])
        if k:
            gmap[norm(k)] = r

    cout = list()
    for name, score in pm.get("cpu", {}).items():
        sp = cmap.get(norm(name), {})
        pcie, mem, arch, tdp, igpu, iscore, bw = cpu_meta(name)
        cn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores"]))
        tn = re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads"]))
        bclk = getv(sp, ["baseclock", "clock", "frequency"])
        mclk = getv(sp, ["boostclock", "turboclock"])
        c_str = f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "多核心")
        k_str = f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "動態加速")
        l2 = getv(sp, ["l2cache", "l2"]) or "依架構"
        l3 = getv(sp, ["l3cache", "l3", "cache"]) or "依型號"
        cache_str = f"L1 依核心\nL2: {l2}\nL3: {l3}"
        tdp_val = safe_float(getv(sp, ["tdp", "power"]))
        if tdp_val > 0:
            tdp = f"{int(tdp_val)}W"
        a_raw = getv(sp, ["codename", "microarchitecture", "architecture"])
        if a_raw:
            arch = a_raw
        s12 = f"{(bw * 0.65 / 8.0):.1f} t/s"
        s26 = f"{(bw * 0.65 / 2.8):.1f} t/s"
        s35 = f"{(bw * 0.65 / 2.2):.1f} t/s"
        cout.append((int(score), [name, f"{c_str}\n{k_str}", mem, arch, pcie, cache_str, tdp, str(score), igpu, str(iscore), s12, s26, s35]))

    gout = list()
    for name, score in pm.get("gpu", {}).items():
        sp = gmap.get(norm(name), {})
        pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw = gpu_meta(name)
        v_val = safe_float(getv(sp, ["memorysize", "vram", "memory"]))
        if v_val > 0:
            vram = v_val
            b_val = safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
            if b_val > 0:
                bw = b_val
            mem = f"{int(vram)}GB VRAM\n{int(bw)} GB/s"
        t_val = safe_float(getv(sp, ["tdp", "power"]))
        if t_val > 0:
            tdp = f"{int(t_val)}W"
        v12, v26, v35 = bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2
        s12 = f"{v12:.1f} t/s" if vram >= 8 else f"{v12:.1f} t/s (VRAM不足需分載RAM)"
        s26 = f"{v26:.1f} t/s" if vram >= 16 else f"{v26:.1f} t/s (VRAM不足需分載RAM)"
        s35 = f"{v35:.1f} t/s" if vram >= 24 else f"{v35:.1f} t/s (VRAM不足需分載RAM)"
        gout.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), s12, s26, s35]))

    cout.sort(key=lambda x: x[0])
    gout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADERS)
        for _, r in cout:
            w.writerow(r)
        for _, r in gout:
            w.writerow(r)
    print(f"建庫完成：CPU {len(cout)} 筆 + GPU {len(gout)} 筆")

run_build()
