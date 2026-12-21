import json
import csv
import re
import os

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
    for token in ["amd ", "intel ", "nvidia ", "geforce ", "radeon ", "(r)", "(tm)", "cpu", "apu", "processor", "graphics", "gpu", "@"]:
        s = s.replace(token, " ")
    s = re.sub(r'\d+\.\d+\s*ghz', '', s)
    return re.sub(r'[^a-z0-9]+', '', s)

def get_val(row, keywords):
    for k, v in row.items():
        if not k or v is None:
            continue
        ck = k.lower().replace(" ", "").replace("_", "")
        if any(kw in ck for kw in keywords):
            val = str(v).strip()
            if val and val.lower() not in ["na", "n/a", "none", "null", "unknown", "-"]:
                return val
    return ""

def infer_cpu_meta(name):
    n = name.lower()
    if "threadripper" in n and ("79" in n or "99" in n):
        return "148總/140可用 (PCIe 5.0)", "多CCD(工作站)\n384 GB/s", "zen4/zen5", "350W", "無", 0, 384.0
    if "threadripper" in n:
        return "128總/120可用 (PCIe 4.0)", "多CCD(工作站)\n204.8 GB/s", "zen3", "280W", "無", 0, 204.8
    if "epyc" in n and ("9" in n or "8" in n):
        return "128總/128可用 (PCIe 5.0)", "多CCD(伺服器)\n576 GB/s", "zen4/zen5", "400W", "無", 0, 576.0
    if "epyc" in n:
        return "128總/128可用 (PCIe 4.0)", "多CCD(伺服器)\n204.8 GB/s", "zen3", "280W", "無", 0, 204.8
    if "ryzen ai max" in n:
        return "16總/16可用 (PCIe 4.0)", "APU(高頻寬)\n256 GB/s", "zen5", "55W", "Radeon 8060S/8050S", 9000, 256.0
    if "ryzen ai" in n:
        return "16總/16可用 (PCIe 4.0)", "1ccd(APU)\n96 GB/s", "zen5", "28W", "Radeon 880M/890M", 3200, 96.0
    if "ryzen" in n and any(k in n for k in ["75", "76", "77", "78", "79", "85", "86", "87", "88", "89", "95", "96", "97", "98", "99"]):
        igpu = "無" if n.split()[-1].endswith("f") else "Radeon(2200mhz)"
        return "28總/24可用 (PCIe 5.0)", "桌上型/行動平台\n96 GB/s", "zen4/zen5", "65W–120W", igpu, (0 if igpu == "無" else 600), 96.0
    if "ryzen" in n:
        igpu = "Vega 內顯" if any(x in n for x in ["g", "u", "h"]) else "無"
        return "24總/20可用 (PCIe 4.0)", "1ccd/2ccd\n51.2 GB/s", "zen3", "65W", igpu, (1200 if igpu != "無" else 0), 51.2
    if "core ultra" in n:
        return "20總/20可用 (PCIe 5.0)", "Tile模組\n119.5 GB/s", "ultra 100/200", "28W–65W", "Intel Arc 內顯", 2600, 119.5
    if "xeon" in n:
        return "80總/80可用 (PCIe 5.0)", "工作站/伺服器\n307.2 GB/s", "Xeon Scalable/W", "225W", "無", 0, 307.2
    if any(k in n for k in ["12", "13", "14"]) and ("i3-" in n or "i5-" in n or "i7-" in n or "i9-" in n):
        igpu = "無" if n.endswith("f") or n.endswith("kf") else "UHD 770"
        return "20總/20可用 (16 PCIe 5.0)", "單晶片\n89.6 GB/s", "12–14 代", "65W–125W", igpu, (0 if igpu == "無" else 850), 89.6
    if "apple m" in n:
        bw = 400.0 if "max" in n else (200.0 if "pro" in n else 120.0)
        return "統一記憶體匯流排", f"SoC(Apple Silicon)\n{bw} GB/s", "Apple M 系列", "20W–40W", "Apple GPU", 8500, bw
    return "16總/16可用 (PCIe 3.0)", "標準平台\n42.6 GB/s", "通用架構", "65W", "基礎內顯/無", 0, 42.6

def infer_gpu_meta(name):
    n = name.lower()
    brand = "nvidia 顯卡" if any(k in n for k in ["rtx", "gtx", "gt ", "quadro", "tesla", "a100", "a40", "h100", "h200", "l40"]) else (
            "amd顯卡" if any(k in n for k in ["radeon", "rx ", "instinct", "vega"]) else "intel顯卡")
    
    GPU_TABLE = [
        ("5090", "PCIE 5.0 x16", "32GB GDDR7\n1792 GB/s", "Blackwell", "1x 16pin (12V-2x6)", "575W", "家用桌面旗艦", "21760核(CUDA)\n2407mhz", 32, 1792.0),
        ("5080", "PCIE 5.0 x16", "16GB GDDR7\n960 GB/s", "Blackwell", "1x 16pin (12V-2x6)", "360W", "家用桌面高階", "10752核(CUDA)\n2617mhz", 16, 960.0),
        ("5070 ti", "PCIE 5.0 x16", "16GB GDDR7\n896 GB/s", "Blackwell", "1x 16pin (12V-2x6)", "300W", "家用桌面中高階", "8960核(CUDA)\n2452mhz", 16, 896.0),
        ("5070", "PCIE 5.0 x16", "12GB GDDR7\n672 GB/s", "Blackwell", "1x 16pin (12V-2x6)", "250W", "家用桌面中階", "6144核(CUDA)\n2512mhz", 12, 672.0),
        ("4090", "PCIE 4.0 x16", "24GB GDDR6X\n1008 GB/s", "Ada Lovelace", "1x 16pin (12VHPWR)", "450W", "家用桌面旗艦", "16384核(CUDA)\n2520mhz", 24, 1008.0),
        ("4080", "PCIE 4.0 x16", "16GB GDDR6X\n717 GB/s", "Ada Lovelace", "1x 16pin (12VHPWR)", "320W", "家用桌面高階", "9728核(CUDA)\n2505mhz", 16, 717.0),
        ("4070 ti", "PCIE 4.0 x16", "12GB GDDR6X\n504 GB/s", "Ada Lovelace", "1x 16pin (12VHPWR)", "285W", "家用桌面中高階", "7680核(CUDA)\n2610mhz", 12, 504.0),
        ("4070", "PCIE 4.0 x16", "12GB GDDR6X\n504 GB/s", "Ada Lovelace", "1x 8pin", "200W", "家用桌面中階", "5888核(CUDA)\n2475mhz", 12, 504.0),
        ("4060 ti", "PCIE 4.0 x8", "8GB/16GB GDDR6\n288 GB/s", "Ada Lovelace", "1x 8pin", "160W", "家用桌面主流", "4352核(CUDA)\n2535mhz", 8, 288.0),
        ("4060", "PCIE 4.0 x8", "8GB GDDR6\n272 GB/s", "Ada Lovelace", "1x 8pin", "115W", "家用桌面主流", "3072核(CUDA)\n2460mhz", 8, 272.0),
        ("3090", "PCIE 4.0 x16", "24GB GDDR6X\n936 GB/s", "Ampere", "2x 8pin", "350W", "家用桌面旗艦", "10496核(CUDA)\n1695mhz", 24, 936.0),
        ("3080", "PCIE 4.0 x16", "10GB GDDR6X\n760 GB/s", "Ampere", "2x 8pin", "320W", "家用桌面高階", "8704核(CUDA)\n1710mhz", 10, 760.0),
        ("3070", "PCIE 4.0 x16", "8GB GDDR6\n448 GB/s", "Ampere", "1x 8pin", "220W", "家用桌面中階", "5888核(CUDA)\n1725mhz", 8, 448.0),
        ("3060 ti", "PCIE 4.0 x16", "8GB GDDR6\n448 GB/s", "Ampere", "1x 8pin", "200W", "家用桌面主流", "4864核(CUDA)\n1665mhz", 8, 448.0),
        ("3060", "PCIE 4.0 x16", "12GB GDDR6\n360 GB/s", "Ampere", "1x 8pin", "170W", "家用桌面主流", "3584核(CUDA)\n1777mhz", 12, 360.0),
        ("h100", "PCIE 5.0 x16 / SXM5", "80GB HBM3\n3350 GB/s", "Hopper", "OAM模組 / 16pin", "700W", "Server AI/運算卡", "16896核(CUDA)\n1980mhz", 80, 3350.0),
        ("a100", "PCIE 4.0 x16 / SXM4", "80GB HBM2e\n2039 GB/s", "Ampere", "OAM模組 / 8pin", "400W", "Server AI/運算卡", "6912核(CUDA)\n1410mhz", 80, 2039.0),
        ("9070 xt", "PCIE 5.0 x16", "16GB GDDR6\n640 GB/s", "RDNA 4", "2x 8pin", "304W", "家用桌面中高階", "4096核(SP)\n2970mhz", 16, 640.0),
        ("9070", "PCIE 5.0 x16", "16GB GDDR6\n640 GB/s", "RDNA 4", "2x 8pin", "220W", "家用桌面中階", "3584核(SP)\n2520mhz", 16, 640.0),
        ("7900 xtx", "PCIE 4.0 x16", "24GB GDDR6\n960 GB/s", "RDNA 3", "2x 8pin", "355W", "家用桌面旗艦", "6144核(SP)\n2500mhz", 24, 960.0),
        ("7900 xt", "PCIE 4.0 x16", "20GB GDDR6\n800 GB/s", "RDNA 3", "2x 8pin", "315W", "家用桌面高階", "5376核(SP)\n2400mhz", 20, 800.0),
        ("7800 xt", "PCIE 4.0 x16", "16GB GDDR6\n624 GB/s", "RDNA 3", "2x 8pin", "263W", "家用桌面中階", "3840核(SP)\n2430mhz", 16, 624.0),
        ("6800 xt", "PCIE 4.0 x16", "16GB GDDR6\n512 GB/s", "RDNA 2", "2x 8pin", "300W", "家用桌面高階", "4608核(SP)\n2250mhz", 16, 512.0),
        ("b580", "PCIE 4.0 x8", "12GB GDDR6\n456 GB/s", "Battlemage (Xe2)", "1x 8pin", "190W", "家用桌面主流", "20 Xe2核\n2670mhz", 12, 456.0),
        ("a770", "PCIE 4.0 x16", "16GB GDDR6\n560 GB/s", "Alchemist (Xe)", "8pin + 6pin", "225W", "家用桌面主流", "32 Xe核\n2100mhz", 16, 560.0)
    ]

    if "laptop" not in n and "mobile" not in n:
        for key, pcie, mem, arch, plug, tdp, tier, cores_clk, vram, bw in GPU_TABLE:
            if key in n:
                return pcie, mem, arch, brand, plug, tdp, tier, cores_clk, vram, bw

    if "laptop" in n or "mobile" in n or n.endswith("m"):
        return "PCIE 4.0 x8", "8GB GDDR6\n256 GB/s", "行動版架構", brand, "Notebook內建", "115W", "Notebook主流", "多核心架構\n1800mhz", 8, 256.0
    return "PCIE 4.0 x16", "8GB GDDR6\n256 GB/s", "標準架構", brand, "1x 8pin", "150W", "家用桌面入門/主流", "標準核心配置\n1700mhz", 8, 256.0
def calc_ai_cpu(bw):
    return f"{(bw * 0.65 / 8.0):.1f} t/s", f"{(bw * 0.65 / 2.8):.1f} t/s", f"{(bw * 0.65 / 2.2):.1f} t/s"

def calc_ai_gpu(vram, bw):
    s12, s26, s35 = bw * 0.80 / 8.0, bw * 0.80 / 2.8, bw * 0.80 / 2.2
    r12 = f"{s12:.1f} t/s" if vram >= 8 else f"{s12:.1f} t/s (VRAM不足需分載RAM)"
    r26 = f"{s26:.1f} t/s" if vram >= 16 else f"{s26:.1f} t/s (VRAM不足需分載RAM)"
    r35 = f"{s35:.1f} t/s" if vram >= 24 else f"{s35:.1f} t/s (VRAM不足需分載RAM)"
    return r12, r26, r35

def main():
    pm_data = {"cpu": {}, "gpu": {}}
    if os.path.exists(PASSMARK_FILE):
        with open(PASSMARK_FILE, "r", encoding="utf-8") as f:
            pm_data = json.load(f)

    specs_data = {"cpu": list(), "gpu": list()}
    if os.path.exists(SPECS_FILE):
        with open(SPECS_FILE, "r", encoding="utf-8") as f:
            specs_data = json.load(f)

    cpu_spec_map = {}
    for r in specs_data.get("cpu", list()):
        raw_n = get_val(r, ["cpuname", "name", "model"])
        if raw_n:
            norm = normalize_name(raw_n)
            if norm not in cpu_spec_map or len(str(r)) > len(str(cpu_spec_map[norm])):
                cpu_spec_map[norm] = r

    gpu_spec_map = {}
    for r in specs_data.get("gpu", list()):
        raw_n = get_val(r, ["name", "gpu", "model"])
        if raw_n:
            norm = normalize_name(raw_n)
            if norm not in gpu_spec_map or len(str(r)) > len(str(gpu_spec_map[norm])):
                gpu_spec_map[norm] = r

    cpu_rows_out = list()
    for name, score in pm_data.get("cpu", {}).items():
        sp = cpu_spec_map.get(normalize_name(name), {})
        col_pcie, col_mem, col_c, col_f, col_h, col_i, bw = infer_cpu_meta(name)

        cores_raw = get_val(sp, ["cores", "numcores", "totalcores"])
        threads_raw = get_val(sp, ["threads", "numthreads"])
        base_clk = get_val(sp, ["baseclock", "clock", "frequency"])
        boost_clk = get_val(sp, ["boostclock", "turboclock", "maxclock"])

        c_num = re.sub(r'[^\d]', '', cores_raw)
        t_num = re.sub(r'[^\d]', '', threads_raw)
        core_str = f"{c_num}核/{t_num}線程" if (c_num and t_num) else (f"{c_num}核" if c_num else "多核心")
        clk_str = f"{base_clk}–{boost_clk}" if (base_clk and boost_clk) else (boost_clk or base_clk or "動態加速")
        col_cores = f"{core_str}\n{clk_str}"

        l2 = get_val(sp, ["l2cache", "l2"])
        l3 = get_val(sp, ["l3cache", "l3", "cache"])
        col_cache = f"L1 依核心配置\nL2: {l2 or '依架構'}\nL3: {l3 or '依型號'}"

        tdp_raw = get_val(sp, ["tdp", "power"])
        if tdp_raw:
            tdp_digits = re.sub(r'[^\d.]', '', tdp_raw)
            if tdp_digits:
                col_f = f"{tdp_digits}W"

        arch_raw = get_val(sp, ["codename", "microarchitecture", "architecture"])
        if arch_raw:
            col_c = arch_raw

        ai12, ai26, ai35 = calc_ai_cpu(bw)
        cpu_rows_out.append({
            "score": int(score),
            "row": [name, col_cores, col_mem, col_c, col_pcie, col_cache, col_f, str(score), col_h, str(col_i), ai12, ai26, ai35]
        })

    gpu_rows_out = list()
    for name, score in pm_data.get("gpu", {}).items():
        sp = gpu_spec_map.get(normalize_name(name), {})
        col_pcie, col_mem, col_c, col_brand, col_power_plug, col_f, col_tier, col_h, vram, bw = infer_gpu_meta(name)

        mem_sz = get_val(sp, ["memorysize", "vram", "memory"])
        mem_bw = get_val(sp, ["bandwidth", "memorybandwidth"])
        if mem_sz:
            v_num = re.sub(r'[^\d.]', '', mem_sz)
            if v_num and float(v_num) > 0:
                vram = float(v_num)
                b_num = re.sub(r'[^\d.]', '', mem_bw) if mem_bw else ""
                if b_num and float(b_num) > 0:
                    bw = float(b_num)
                col_mem = f"{int(vram)}GB VRAM\n{int(bw)} GB/s"

        tdp_gpu = get_val(sp, ["tdp", "power"])
        if tdp_gpu:
            t_num = re.sub(r'[^\d.]', '', tdp_gpu)
            if t_num and float(t_num) > 0:
                col_f = f"{int(float(t_num))}W"

        ai12, ai26, ai35 = calc_ai_gpu(vram, bw)
        gpu_rows_out.append({
            "score": int(score),
            "row": [name, col_brand, col_mem, col_c, col_pcie, col_power_plug, col_f, col_tier, col_h, str(score), ai12, ai26, ai35]
        })

    cpu_rows_out.sort(key=lambda x: x["score"])
    gpu_rows_out.sort(key=lambda x: x["score"])

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADERS)
        for item in cpu_rows_out:
            writer.writerow(item["row"])
        for item in gpu_rows_out:
            writer.writerow(item["row"])

    print(f"建庫完成！CPU {len(cpu_rows_out)} 筆 + GPU {len(gpu_rows_out)} 筆")

if __name__ == "__main__":
    main()
