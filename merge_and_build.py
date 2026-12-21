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

# 補全開源庫尚未收錄之最新旗艦規格 (核心/線程, 基礎-加速時脈, L2, L3, 代號)
LATEST_SPECS = {
    "xeon6980e": ("144核/144線程", "2.0–3.2 GHz", "108 MB", "108 MB", "Sierra Forest"),
    "xeon6972p": ("96核/192線程", "2.4–3.9 GHz", "192 MB", "480 MB", "Granite Rapids"),
    "epyc9956": ("128核/256線程", "2.5–3.7 GHz", "128 MB", "512 MB", "Turin (Zen 5)"),
    "epyc9755": ("128核/256線程", "2.7–4.1 GHz", "128 MB", "512 MB", "Turin (Zen 5)"),
    "epyc9655": ("96核/192線程", "2.6–4.5 GHz", "96 MB", "384 MB", "Turin (Zen 5)"),
    "ryzen99950x": ("16核/32線程", "4.3–5.7 GHz", "16 MB", "64 MB", "Granite Ridge (Zen 5)"),
    "ryzen99900x": ("12核/24線程", "4.4–5.6 GHz", "12 MB", "64 MB", "Granite Ridge (Zen 5)"),
    "ryzen79800x3d": ("8核/16線程", "4.7–5.2 GHz", "8 MB", "96 MB", "Granite Ridge (Zen 5)"),
    "coreultra9285k": ("24核/24線程", "3.7–5.7 GHz", "40 MB", "36 MB", "Arrow Lake"),
    "coreultra7265k": ("20核/20線程", "3.9–5.5 GHz", "36 MB", "30 MB", "Arrow Lake")
}

def safe_float(s):
    m = re.search(r'\d+(?:\.\d+)?', str(s or ""))
    return float(m.group(0)) if m else 0.0

def norm(s):
    x = str(s).lower().split("@")[0]
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "with", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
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
    if "4090" in n and "laptop" not in n:
        return "PCIE 4.0 x16", "24GB GDDR6X\n1008 GB/s", "Ada Lovelace", brand, "1x 16pin", "450W", "家用旗艦", "16384核\n2520mhz", 24, 1008.0
    return "PCIE 4.0 x16", "8GB GDDR6\n256 GB/s", "標準架構", brand, "1x 8pin", "150W", "家用主流", "標準核心\n1800mhz", 8, 256.0
def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    sp_all = json.load(open(SPECS_FILE, "r", encoding="utf-8")) if os.path.exists(SPECS_FILE) else {"cpu": [], "gpu": []}
    cmap = {norm(getv(r, ["cpuname", "name", "model"])): r for r in sp_all.get("cpu", []) if getv(r, ["cpuname", "name", "model"])}
    gmap = {norm(getv(r, ["name", "gpu", "model"])): r for r in sp_all.get("gpu", []) if getv(r, ["name", "gpu", "model"])}

    cout = []
    for name, score in pm.get("cpu", {}).items():
        nk = norm(name)
        sp = cmap.get(nk, {})
        pcie, mem, arch, tdp, igpu, iscore, bw = cpu_meta(name)
        cn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores", "totalcores"]))
        tn = re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads", "totalthreads"]))
        bclk = getv(sp, ["baseclock", "clock", "frequency", "basefrequency"])
        mclk = getv(sp, ["boostclock", "turboclock", "maxturbo", "boostfrequency"])
        c_str = f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "多核心")
        k_str = f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "動態加速")
        l2, l3 = getv(sp, ["l2cache", "l2"]) or "依架構", getv(sp, ["l3cache", "l3", "cache"]) or "依型號"
        if nk in LATEST_SPECS:
            c_str, k_str, l2, l3, arch = LATEST_SPECS[nk]
        elif getv(sp, ["codename", "microarchitecture", "architecture"]):
            arch = getv(sp, ["codename", "microarchitecture", "architecture"])
        if safe_float(getv(sp, ["tdp", "power"])) > 0:
            tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W"
        s12, s26, s35 = f"{(bw*0.65/8.0):.1f} t/s", f"{(bw*0.65/2.8):.1f} t/s", f"{(bw*0.65/2.2):.1f} t/s"
        cout.append((int(score), [name, f"{c_str}\n{k_str}", mem, arch, pcie, f"L1 依核心\nL2: {l2}\nL3: {l3}", tdp, str(score), igpu, str(iscore), s12, s26, s35]))

    gout = []
    for name, score in pm.get("gpu", {}).items():
        sp = gmap.get(norm(name), {})
        pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw = gpu_meta(name)
        v_val, b_val = safe_float(getv(sp, ["memorysize", "vram", "memory"])), safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
        if v_val > 0:
            vram, bw = v_val, (b_val if b_val > 0 else bw)
            mem = f"{int(vram)}GB VRAM\n{int(bw)} GB/s"
        if safe_float(getv(sp, ["tdp", "power"])) > 0:
            tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W"
        v12, v26, v35 = bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2
        s12 = f"{v12:.1f} t/s" if vram >= 8 else f"{v12:.1f} t/s (VRAM不足需分載RAM)"
        s26 = f"{v26:.1f} t/s" if vram >= 16 else f"{v26:.1f} t/s (VRAM不足需分載RAM)"
        s35 = f"{v35:.1f} t/s" if vram >= 24 else f"{v35:.1f} t/s (VRAM不足需分載RAM)"
        gout.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), s12, s26, s35]))

    cout.sort(key=lambda x: x[0]); gout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(CSV_HEADERS)
        for _, r in cout + gout: w.writerow(r)
    print(f"建庫完成：CPU {len(cout)} 筆 + GPU {len(gout)} 筆")

run_build()
