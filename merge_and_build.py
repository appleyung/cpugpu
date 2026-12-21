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

LATEST_SPECS = {
    "xeon6980e": ("144核/144線程", "2.0–3.2 GHz", "108 MB", "108 MB", "Sierra Forest"),
    "epyc9956": ("128核/256線程", "2.5–3.7 GHz", "128 MB", "512 MB", "Turin (Zen 5)"),
    "epyc9996": ("192核/384線程", "2.4–3.8 GHz", "192 MB", "512 MB", "Turin Dense"),
    "ryzen99950x": ("16核/32線程", "4.3–5.7 GHz", "16 MB", "64 MB", "Granite Ridge (Zen 5)"),
    "ryzen79800x3d": ("8核/16線程", "4.7–5.2 GHz", "8 MB", "96 MB", "Granite Ridge (Zen 5)"),
    "coreultra9285k": ("24核/24線程", "3.7–5.7 GHz", "40 MB", "36 MB", "Arrow Lake")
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
        ck = re.sub(r'[^a-z0-9]+', '', k.lower())
        for kw in keys:
            if kw in ck and str(v).strip() and str(v).strip().lower() not in ["na", "n/a", "none", "null", "-"]:
                return str(v).strip()
    return ""
def cpu_meta(name):
    n = name.lower()
    is_mob = any(x in n for x in ["hx", "hs", "h ", "u ", "p ", "m ", "mobile", "laptop"]) or bool(re.search(r'\d{4,5}[hu]\b', n))
    plat = "移動平台" if is_mob else "個人電腦"
    if "epyc" in n:
        return "128總/128可用 (PCIe 5.0)", "伺服器 | Socket SP5/SP3\n384 GB/s", "EPYC (Zen)", "300W", "無", 0, 384.0
    if "xeon" in n:
        return "80總/80可用 (PCIe 5.0)", "伺服器 | Socket LGA4677/4710\n307.2 GB/s", "Xeon", "225W", "無", 0, 307.2
    if "threadripper" in n:
        return "128總/120可用 (PCIe 5.0)", "工作站 | Socket sTR5/sTRX4\n256 GB/s", "Threadripper", "280W", "無", 0, 256.0
    if "ryzen" in n:
        has_g = is_mob or any(k in n for k in ["g", "ge", "ai", "7000", "8000", "9000"]) and "f" not in n.split()[-1]
        ig, isc = ("Radeon 內顯\n2200mhz", 2800) if has_g else ("無", 0)
        if re.search(r'ryzen\s+\d\s+[789]\d{3}', n):
            return "28總/24可用 (PCIe 5.0)", f"{plat} | Socket AM5\n83.2 GB/s", "Zen 4 / Zen 5", "65W–170W", ig, isc, 83.2
        return "24總/20可用 (PCIe 4.0)", f"{plat} | Socket AM4\n51.2 GB/s", "Zen / Zen 2 / Zen 3", "65W–105W", ig, isc, 51.2
    if "fx-" in n or "fx " in n:
        return "16總/16可用 (PCIe 2.0)", "個人電腦 | Socket AM3+\n29.8 GB/s", "Piledriver / Bulldozer", "95W–125W", "無", 0, 29.8
    if "phenom" in n:
        return "16總/16可用 (PCIe 2.0)", "個人電腦 | Socket AM3/AM2+\n21.3 GB/s", "K10 Stars", "95W–125W", "無", 0, 21.3
    if any(k in n for k in ["a10-", "a8-", "a6-", "a4-", "athlon"]):
        sk = "Socket AM4" if any(k in n for k in ["3000g", "200ge", "220ge", "240ge"]) else "Socket FM2+/FM2"
        return "16總/16可用 (PCIe 3.0)", f"{plat} | {sk}\n34.1 GB/s", "Kaveri / Excavator / Zen", "65W", "Radeon 內顯\n800mhz", 850, 34.1
    if "core ultra" in n:
        sk = "BGA 筆電封裝" if is_mob else "Socket LGA1851"
        return "24總/20可用 (PCIe 5.0)", f"{plat} | {sk}\n102.4 GB/s", "Arrow / Meteor Lake", "28W–125W", "Intel Arc 內顯\n2000mhz", 3200, 102.4
    if "core" in n:
        no_ig = n.split()[-1].endswith("f") or n.split()[-1].endswith("kf")
        ig, isc = ("無", 0) if no_ig else ("Intel UHD / Iris 內顯\n1500mhz", 1500)
        m = re.search(r'i[3579]-(\d{2})', n)
        gen = int(m.group(1)) if m else 10
        if gen >= 12:
            sk, arch, bw = ("BGA 筆電封裝" if is_mob else "Socket LGA1700"), "Alder / Raptor Lake", 76.8
        elif gen >= 10:
            sk, arch, bw = ("BGA 筆電封裝" if is_mob else "Socket LGA1200"), "Comet / Rocket Lake", 46.9
        elif gen >= 6:
            sk, arch, bw = ("BGA 筆電封裝" if is_mob else "Socket LGA1151"), "Skylake / Coffee Lake", 38.4
        else:
            sk, arch, bw = ("BGA 筆電封裝" if is_mob else "Socket LGA1150/1155"), "Sandy / Haswell", 25.6
        return "20總/16可用 (PCIe 4.0/5.0)", f"{plat} | {sk}\n{bw} GB/s", arch, "65W–125W", ig, isc, bw
    if "apple m" in n:
        bw = 400.0 if "max" in n else (200.0 if "pro" in n else 120.0)
        return "統一記憶體匯流排", f"移動平台 | Apple Silicon\n{bw} GB/s", "Apple M系列", "25W", "Apple GPU 內顯\n1398mhz", 9500, bw
    return "16總/16可用 (PCIe 3.0)", f"{plat} | 標準插槽\n32.0 GB/s", "x86 經典架構", "65W", "基礎內顯", 400, 32.0
def gpu_meta(name):
    n = name.lower()
    is_mob = any(x in n for x in ["laptop", "mobile", "max-q"])
    plat = "移動平台" if is_mob else "個人電腦"
    brand = "amd顯卡" if any(k in n for k in ["radeon", "rx ", "hd ", "r9 ", "r7 ", "vega", "instinct"]) else ("intel顯卡" if any(k in n for k in ["arc ", "intel"]) else "nvidia 顯卡")
    if any(k in n for k in ["h100", "h200", "a100", "v100", "l40", "instinct", "mi300", "mi250", "tesla"]):
        return "PCIE 5.0 x16", "伺服器 | 80GB HBM3\n2039 GB/s", "資料中心架構", brand, "OAM/16pin", "400W", "Server AI卡", "Tensor核心\n1980mhz", 80, 2039.0
    rules = [
        ("5090", "PCIE 5.0 x16", "32GB GDDR7\n1792 GB/s", "Blackwell", "1x 16pin", "575W", "家用旗艦", "21760核\n2407mhz", 32, 1792.0),
        ("5080", "PCIE 5.0 x16", "16GB GDDR7\n960 GB/s", "Blackwell", "1x 16pin", "360W", "家用高階", "10752核\n2617mhz", 16, 960.0),
        ("5070", "PCIE 5.0 x16", "12GB GDDR7\n672 GB/s", "Blackwell", "1x 16pin", "250W", "家用中高階", "6144核\n2510mhz", 12, 672.0),
        ("4090", "PCIE 4.0 x16", "24GB GDDR6X\n1008 GB/s", "Ada Lovelace", "1x 16pin", "450W", "家用旗艦", "16384核\n2520mhz", 24, 1008.0),
        ("4080", "PCIE 4.0 x16", "16GB GDDR6X\n717 GB/s", "Ada Lovelace", "1x 16pin", "320W", "家用高階", "9728核\n2505mhz", 16, 717.0),
        ("4070", "PCIE 4.0 x16", "12GB GDDR6X\n504 GB/s", "Ada Lovelace", "1x 8pin/16pin", "200W", "家用中高階", "5888核\n2475mhz", 12, 504.0),
        ("4060", "PCIE 4.0 x8", "8GB GDDR6\n272 GB/s", "Ada Lovelace", "1x 8pin", "115W", "家用主流", "3072核\n2460mhz", 8, 272.0),
        ("3090", "PCIE 4.0 x16", "24GB GDDR6X\n936 GB/s", "Ampere", "2x 8pin", "350W", "上代旗艦", "10496核\n1695mhz", 24, 936.0),
        ("3080", "PCIE 4.0 x16", "10GB GDDR6X\n760 GB/s", "Ampere", "2x 8pin", "320W", "上代高階", "8704核\n1710mhz", 10, 760.0),
        ("3070", "PCIE 4.0 x16", "8GB GDDR6\n448 GB/s", "Ampere", "1x 8pin", "220W", "上代中高階", "5888核\n1725mhz", 8, 448.0),
        ("3060", "PCIE 4.0 x16", "12GB GDDR6\n360 GB/s", "Ampere", "1x 8pin", "170W", "經典主流", "3584核\n1777mhz", 12, 360.0),
        ("1660", "PCIE 3.0 x16", "6GB GDDR5/GDDR6\n336 GB/s", "Turing", "1x 8pin", "120W", "經典甜品卡", "1408核\n1785mhz", 6, 336.0),
        ("1650", "PCIE 3.0 x16", "4GB GDDR6\n192 GB/s", "Turing", "免外接/6pin", "75W", "經典入門卡", "896核\n1590mhz", 4, 192.0),
        ("1080", "PCIE 3.0 x16", "8GB GDDR5X\n320 GB/s", "Pascal", "1x 8pin", "180W", "經典旗艦", "2560核\n1733mhz", 8, 320.0),
        ("1060", "PCIE 3.0 x16", "6GB GDDR5\n192 GB/s", "Pascal", "1x 6pin", "120W", "經典甜品卡", "1280核\n1708mhz", 6, 192.0),
        ("7900 xtx", "PCIE 4.0 x16", "24GB GDDR6\n960 GB/s", "RDNA 3", "2x 8pin", "355W", "家用旗艦", "6144核\n2500mhz", 24, 960.0),
        ("7900", "PCIE 4.0 x16", "20GB GDDR6\n800 GB/s", "RDNA 3", "2x 8pin", "300W", "家用高階", "5376核\n2400mhz", 20, 800.0),
        ("7800", "PCIE 4.0 x16", "16GB GDDR6\n624 GB/s", "RDNA 3", "2x 8pin", "263W", "家用中高階", "3840核\n2430mhz", 16, 624.0),
        ("7700", "PCIE 4.0 x16", "12GB GDDR6\n432 GB/s", "RDNA 3", "2x 8pin", "245W", "家用主流", "3456核\n2544mhz", 12, 432.0),
        ("6900", "PCIE 4.0 x16", "16GB GDDR6\n512 GB/s", "RDNA 2", "2x 8pin", "300W", "上代旗艦", "5120核\n2250mhz", 16, 512.0),
        ("6800", "PCIE 4.0 x16", "16GB GDDR6\n512 GB/s", "RDNA 2", "2x 8pin", "250W", "上代高階", "3840核\n2105mhz", 16, 512.0),
        ("6700", "PCIE 4.0 x16", "12GB GDDR6\n384 GB/s", "RDNA 2", "1x 8pin+6pin", "230W", "經典主流", "2560核\n2581mhz", 12, 384.0),
        ("6600", "PCIE 4.0 x8", "8GB GDDR6\n224 GB/s", "RDNA 2", "1x 8pin", "132W", "經典甜品卡", "1792核\n2491mhz", 8, 224.0),
        ("580", "PCIE 3.0 x16", "8GB GDDR5\n256 GB/s", "Polaris", "1x 8pin", "185W", "經典甜品卡", "2304核\n1340mhz", 8, 256.0),
        ("7850", "PCIE 3.0 x16", "2GB GDDR5\n153.6 GB/s", "GCN 1.0 (Pitcairn)", "1x 6pin", "130W", "經典神卡", "1024核\n860mhz", 2, 153.6),
        ("7970", "PCIE 3.0 x16", "3GB GDDR5\n264 GB/s", "GCN 1.0 (Tahiti)", "1x 8pin+6pin", "250W", "經典旗艦", "2048核\n925mhz", 3, 264.0),
        ("b580", "PCIE 4.0 x8", "12GB GDDR6\n456 GB/s", "Battlemage", "1x 8pin", "190W", "家用主流", "20 Xe核心\n2670mhz", 12, 456.0),
        ("a770", "PCIE 4.0 x16", "16GB GDDR6\n560 GB/s", "Alchemist", "1x 8pin+6pin", "225W", "家用主流", "32 Xe核心\n2100mhz", 16, 560.0)
    ]
    for kw, pcie, mem, arch, plug, tdp, tier, cclk, vram, bw in rules:
        if kw in n:
            return pcie, f"{plat} | {mem}", arch, brand, plug, tdp, tier, cclk, vram, bw
    return "PCIE 4.0 x16", f"{plat} | 8GB GDDR6\n256 GB/s", "標準獨立顯卡架構", brand, "1x 8pin", "150W", "家用主流", "標準核心\n1800mhz", 8, 256.0
def is_actually_cpu(name):
    n = name.lower()
    return any(w in n for w in ["core i", "core ultra", "core 3", "core 5", "core 7", "ryzen", "xeon", "epyc", "threadripper", "pentium", "celeron", "athlon", "phenom", "fx-", "processor"])

def run_build():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    sp_all = json.load(open(SPECS_FILE, "r", encoding="utf-8")) if os.path.exists(SPECS_FILE) else {"cpu": [], "gpu": []}
    cmap = {norm(getv(r, ["cpuname", "name", "model"])): r for r in sp_all.get("cpu", []) if getv(r, ["cpuname", "name", "model"])}
    gmap = {norm(getv(r, ["name", "gpu", "model"])): r for r in sp_all.get("gpu", []) if getv(r, ["name", "gpu", "model"])}

    gout = []
    for name, score in pm.get("gpu", {}).items():
        if is_actually_cpu(name):
            continue
        sp = gmap.get(norm(name), {})
        pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw = gpu_meta(name)
        v_val, b_val = safe_float(getv(sp, ["memorysize", "vram", "memory"])), safe_float(getv(sp, ["bandwidth", "memorybandwidth"]))
        if v_val > 0:
            vram, bw = v_val, (b_val if b_val > 0 else bw)
            plat = mem.split(" | ")[0] if " | " in mem else "個人電腦"
            mem = f"{plat} | {int(vram)}GB VRAM\n{int(bw)} GB/s"
        if safe_float(getv(sp, ["tdp", "power"])) > 0:
            tdp = f"{int(safe_float(getv(sp, ['tdp', 'power'])))}W"
        v12, v26, v35 = bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2
        s12 = f"{v12:.1f} t/s" if vram >= 8 else f"{v12:.1f} t/s (VRAM不足需分載RAM)"
        s26 = f"{v26:.1f} t/s" if vram >= 16 else f"{v26:.1f} t/s (VRAM不足需分載RAM)"
        s35 = f"{v35:.1f} t/s" if vram >= 24 else f"{v35:.1f} t/s (VRAM不足需分載RAM)"
        gout.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), s12, s26, s35]))

    cout = []
    for name, score in pm.get("cpu", {}).items():
        nk = norm(name)
        sp = cmap.get(nk, {})
        pcie, mem, arch, tdp, igpu, iscore, bw = cpu_meta(name)
        cn, tn = re.sub(r'[^\d]', '', getv(sp, ["cores", "numcores"])), re.sub(r'[^\d]', '', getv(sp, ["threads", "numthreads"]))
        bclk, mclk = getv(sp, ["baseclock", "clock"]), getv(sp, ["boostclock", "turboclock"])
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

    gout.sort(key=lambda x: x[0]); cout.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(CSV_HEADERS)
        for _, r in gout + cout: w.writerow(r)
    print(f"建庫完成：GPU {len(gout)} 筆 + CPU {len(cout)} 筆")

run_build()
