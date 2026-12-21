import json, csv, re, os

PASSMARK_FILE = "cache_passmark.json"
SPECS_FILE = "cache_specs.json"
OUTPUT_CSV = "data.csv"

CSV_HEADERS = [
    "名", "核心數與時脈", "架構平台 / 記憶體與頻寬", "代號", "PCIe通道數量",
    "L1 / L2 / L3 快取", "功耗", "CPU分", "顯核（時脈）",
    "顯核分數", "Gemma4 12B Q4 (t/s)", "Gemma4 26B-A4B Q4 (t/s)", "Qwen4 35B-A3B Q4 (t/s)"
]

def normalize_name(name):
    s = str(name).lower()
    for t in ["amd ", "intel ", "nvidia ", "geforce ", "radeon ", "(r)", "(tm)", "cpu", "apu", "processor", "graphics", "gpu", "@"]:
        s = s.replace(t, " ")
    return re.sub(r'[^a-z0-9]+', '', re.sub(r'\d+\.\d+\s*ghz', '', s))

def get_val(row, keywords):
    for k, v in row.items():
        if not k or v is None: continue
        ck = k.lower().replace(" ", "").replace("_", "")
        if any(kw in ck for kw in keywords):
            val = str(v).strip()
            if val and val.lower() not in ["na", "n/a", "none", "null", "unknown", "-"]: return val
    return ""

def infer_cpu_meta(name):
    n = name.lower()
    if "threadripper" in n: return ("148總/140可用 (PCIe 5.0)", "多CCD(工作站)\n384 GB/s", "zen4/zen5", "350W", "無", 0, 384.0) if ("79" in n or "99" in n) else ("128總/120可用 (PCIe 4.0)", "多CCD(工作站)\n204.8 GB/s", "zen3", "280W", "無", 0, 204.8)
    if "epyc" in n: return ("128總/128可用 (PCIe 5.0)", "多CCD(伺服器)\n576 GB/s", "zen4/zen5", "400W", "無", 0, 576.0) if ("9" in n or "8" in n) else ("128總/128可用 (PCIe 4.0)", "多CCD(伺服器)\n204.8 GB/s", "zen3", "280W", "無", 0, 204.8)
    if "ryzen ai max" in n: return "16總/16可用 (PCIe 4.0)", "APU(高頻寬)\n256 GB/s", "zen5", "55W", "Radeon 8060S/8050S", 9000, 256.0
    if "ryzen ai" in n: return "16總/16可用 (PCIe 4.0)", "1ccd(APU)\n96 GB/s", "zen5", "28W", "Radeon 880M/890M", 3200, 96.0
    if "ryzen" in n and any(k in n for k in ["75","76","77","78","79","85","86","87","88","89","95","96","97","98","99"]):
        ig = "無" if n.split()[-1].endswith("f") else "Radeon(2200mhz)"
        return "28總/24可用 (PCIe 5.0)", "桌上型/行動平台\n96 GB/s", "zen4/zen5", "65W–120W", ig, (0 if ig == "無" else 600), 96.0
    if "ryzen" in n: return "24總/20可用 (PCIe 4.0)", "1ccd/2ccd\n51.2 GB/s", "zen3", "65W", "Vega/無", 600, 51.2
    if "core ultra" in n: return "20總/20可用 (PCIe 5.0)", "Tile模組\n119.5 GB/s", "ultra 100/200", "28W–65W", "Intel Arc 內顯", 2600, 119.5
    if "xeon" in n: return "80總/80可用 (PCIe 5.0)", "工作站/伺服器\n307.2 GB/s", "Xeon Scalable/W", "225W", "無", 0, 307.2
    if any(k in n for k in ["12","13","14"]) and ("i3-" in n or "i5-" in n or "i7-" in n or "i9-" in n): return "20總/20可用 (16 PCIe 5.0)", "單晶片\n89.6 GB/s", "12–14 代", "65W–125W", "UHD 770/無", 850, 89.6
    if "apple m" in n:
        bw = 400.0 if "max" in n else (200.0 if "pro" in n else 120.0)
        return "統一記憶體匯流排", f"SoC(Apple Silicon)\n{bw} GB/s", "Apple M 系列", "20W–40W", "Apple GPU", 8500, bw
    return "16總/16可用 (PCIe 3.0)", "標準平台\n42.6 GB/s", "通用架構", "65W", "基礎內顯/無", 0, 42.6
def infer_gpu_meta(name):
    n = name.lower()
    brand = "nvidia 顯卡" if any(k in n for k in ["rtx","gtx","gt ","quadro","tesla","a100","a40","h100","h200","l40"]) else ("amd顯卡" if any(k in n for k in ["radeon","rx ","instinct","vega"]) else "intel顯卡")
    TBL = [
        ("5090","PCIE 5.0 x16","32GB GDDR7\n1792 GB/s","Blackwell","1x 16pin (12V-2x6)","575W","家用桌面旗艦","21760核(CUDA)\n2407mhz",32,1792.0),
        ("5080","PCIE 5.0 x16","16GB GDDR7\n960 GB/s","Blackwell","1x 16pin (12V-2x6)","360W","家用桌面高階","10752核(CUDA)\n2617mhz",16,960.0),
        ("5070 ti","PCIE 5.0 x16","16GB GDDR7\n896 GB/s","Blackwell","1x 16pin (12V-2x6)","300W","家用桌面中高階","8960核(CUDA)\n2452mhz",16,896.0),
        ("5070","PCIE 5.0 x16","12GB GDDR7\n672 GB/s","Blackwell","1x 16pin (12V-2x6)","250W","家用桌面中階","6144核(CUDA)\n2512mhz",12,672.0),
        ("4090","PCIE 4.0 x16","24GB GDDR6X\n1008 GB/s","Ada Lovelace","1x 16pin (12VHPWR)","450W","家用桌面旗艦","16384核(CUDA)\n2520mhz",24,1008.0),
        ("4080","PCIE 4.0 x16","16GB GDDR6X\n717 GB/s","Ada Lovelace","1x 16pin (12VHPWR)","320W","家用桌面高階","9728核(CUDA)\n2505mhz",16,717.0),
        ("4070 ti","PCIE 4.0 x16","12GB GDDR6X\n504 GB/s","Ada Lovelace","1x 16pin (12VHPWR)","285W","家用桌面中高階","7680核(CUDA)\n2610mhz",12,504.0),
        ("4070","PCIE 4.0 x16","12GB GDDR6X\n504 GB/s","Ada Lovelace","1x 8pin","200W","家用桌面中階","5888核(CUDA)\n2475mhz",12,504.0),
        ("4060","PCIE 4.0 x8","8GB GDDR6\n272 GB/s","Ada Lovelace","1x 8pin","115W","家用桌面主流","3072核(CUDA)\n2460mhz",8,272.0),
        ("3090","PCIE 4.0 x16","24GB GDDR6X\n936 GB/s","Ampere","2x 8pin","350W","家用桌面旗艦","10496核(CUDA)\n1695mhz",24,936.0),
        ("3080","PCIE 4.0 x16","10GB GDDR6X\n760 GB/s","Ampere","2x 8pin","320W","家用桌面高階","8704核(CUDA)\n1710mhz",10,760.0),
        ("3060","PCIE 4.0 x16","12GB GDDR6\n360 GB/s","Ampere","1x 8pin","170W","家用桌面主流","3584核(CUDA)\n1777mhz",12,360.0),
        ("h100","PCIE 5.0 x16","80GB HBM3\n3350 GB/s","Hopper","OAM模組","700W","Server AI/運算卡","16896核(CUDA)\n1980mhz",80,3350.0),
        ("a100","PCIE 4.0 x16","80GB HBM2e\n2039 GB/s","Ampere","OAM模組","400W","Server AI/運算卡","6912核(CUDA)\n1410mhz",80,2039.0),
        ("9070","PCIE 5.0 x16","16GB GDDR6\n640 GB/s","RDNA 4","2x 8pin","260W","家用桌面中高階","3584核(SP)\n2520mhz",16,640.0),
        ("7900 xtx","PCIE 4.0 x16","24GB GDDR6\n960 GB/s","RDNA 3","2x 8pin","355W","家用桌面旗艦","6144核(SP)\n2500mhz",24,960.0),
        ("7800 xt","PCIE 4.0 x16","16GB GDDR6\n624 GB/s","RDNA 3","2x 8pin","263W","家用桌面中階","3840核(SP)\n2430mhz",16,624.0),
        ("b580","PCIE 4.0 x8","12GB GDDR6\n456 GB/s","Battlemage (Xe2)","1x 8pin","190W","家用桌面主流","20 Xe2核\n2670mhz",12,456.0),
        ("a770","PCIE 4.0 x16","16GB GDDR6\n560 GB/s","Alchemist (Xe)","8pin + 6pin","225W","家用桌面主流","32 Xe核\n2100mhz",16,560.0)
    ]
    if "laptop" not in n and "mobile" not in n:
        for k, pcie, mem, arch, plug, tdp, tier, cclk, vram, bw in TBL:
            if k in n: return pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw
    if "laptop" in n or "mobile" in n or n.endswith("m"): return "PCIE 4.0 x8", "8GB GDDR6\n256 GB/s", "行動版架構", brand, "Notebook內建", "115W", "Notebook主流", "多核心架構\n1800mhz", 8, 256.0
    return "PCIE 4.0 x16", "8GB GDDR6\n256 GB/s", "標準架構", brand, "1x 8pin", "150W", "家用桌面入門/主流", "標準核心配置\n1700mhz", 8, 256.0

def calc_ai_cpu(bw):
    return f"{(bw*0.65/8.0):.1f} t/s", f"{(bw*0.65/2.8):.1f} t/s", f"{(bw*0.65/2.2):.1f} t/s"

def calc_ai_gpu(vram, bw):
    s12, s26, s35 = bw*0.80/8.0, bw*0.80/2.8, bw*0.80/2.2
    return (f"{s12:.1f} t/s" if vram>=8 else f"{s12:.1f} t/s (VRAM不足需分載RAM)"), (f"{s26:.1f} t/s" if vram>=16 else f"{s26:.1f} t/s (VRAM不足需分載RAM)"), (f"{s35:.1f} t/s" if vram>=24 else f"{s35:.1f} t/s (VRAM不足需分載RAM)")
def main():
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8")) if os.path.exists(PASSMARK_FILE) else {"cpu": {}, "gpu": {}}
    sp_all = json.load(open(SPECS_FILE, "r", encoding="utf-8")) if os.path.exists(SPECS_FILE) else {"cpu": list(), "gpu": list()}
    c_map = {normalize_name(get_val(r, ["cpuname","name","model"])): r for r in sp_all.get("cpu", list()) if get_val(r, ["cpuname","name","model"])}
    g_map = {normalize_name(get_val(r, ["name","gpu","model"])): r for r in sp_all.get("gpu", list()) if get_val(r, ["name","gpu","model"])}

    c_out = list()
    for name, score in pm.get("cpu", {}).items():
        sp = c_map.get(normalize_name(name), {})
        pcie, mem, arch, tdp, igpu, iscore, bw = infer_cpu_meta(name)
        cn = re.sub(r'[^\d]', '', get_val(sp, ["cores","numcores","totalcores"]))
        tn = re.sub(r'[^\d]', '', get_val(sp, ["threads","numthreads"]))
        bclk, mclk = get_val(sp, ["baseclock","clock","frequency"]), get_val(sp, ["boostclock","turboclock","maxclock"])
        c_str = f"{cn}核/{tn}線程" if (cn and tn) else (f"{cn}核" if cn else "多核心")
        k_str = f"{bclk}–{mclk}" if (bclk and mclk) else (mclk or bclk or "動態加速")
        l2, l3 = get_val(sp, ["l2cache","l2"]), get_val(sp, ["l3cache","l3","cache"])
        cache_str = f"L1 依核心配置\nL2: {l2 or '依架構'}\nL3: {l3 or '依型號'}"
        tdp_d = re.sub(r'[^\d.]', '', get_val(sp, ["tdp","power"]))
        if tdp_d: tdp = f"{tdp_d}W"
        if get_val(sp, ["codename","microarchitecture","architecture"]): arch = get_val(sp, ["codename","microarchitecture","architecture"])
        ai12, ai26, ai35 = calc_ai_cpu(bw)
        c_out.append((int(score), [name, f"{c_str}\n{k_str}", mem, arch, pcie, cache_str, tdp, str(score), igpu, str(iscore), ai12, ai26, ai35]))

    g_out = list()
    for name, score in pm.get("gpu", {}).items():
        sp = g_map.get(normalize_name(name), {})
        pcie, mem, arch, brand, plug, tdp, tier, cclk, vram, bw = infer_gpu_meta(name)
        msz = re.sub(r'[^\d.]', '', get_val(sp, ["memorysize","vram","memory"]))
        if msz and float(msz) > 0:
            vram = float(msz)
            mbw = re.sub(r'[^\d.]', '', get_val(sp, ["bandwidth","memorybandwidth"]))
            if mbw and float(mbw) > 0: bw = float(mbw)
            mem = f"{int(vram)}GB VRAM\n{int(bw)} GB/s"
        tg = re.sub(r'[^\d.]', '', get_val(sp, ["tdp","power"]))
        if tg and float(tg) > 0: tdp = f"{int(float(tg))}W"
        ai12, ai26, ai35 = calc_ai_gpu(vram, bw)
        g_out.append((int(score), [name, brand, mem, arch, pcie, plug, tdp, tier, cclk, str(score), ai12, ai26, ai35]))

    c_out.sort(key=lambda x: x[0])
    g_out.sort(key=lambda x: x[0])
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADERS)
        for _, r in c_out: w.writerow(r)
        for _, r in g_out: w.writerow(r)
    print(f"建庫完成！CPU {len(c_out)} 筆 + GPU {len(g_out)} 筆")

main()
