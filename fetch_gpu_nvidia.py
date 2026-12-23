# ======== [1/2] NVIDIA GPU 規格解析與平台分類 (排除 SoC 內顯誤判) ========
import json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_mem_max, merge_item

def detect_nv_gpu_meta(name):
    nl = name.lower()
    if any(k in nl for k in ["h100", "h200", "b100", "b200", "a100", "v100", "l40", "tesla"]):
        return "Data Center GPU", "伺服器及工作站", ("2 Die CoWoS" if any(x in nl for x in ["b100", "b200"]) else "1 Monolithic")
    if "quadro" in nl or "rtx pro" in nl or re.search(r"\brtx\s+[a2456]\d{3}\b", nl):
        return "RTX PRO / Quadro", ("移動平台" if "laptop" in nl else "伺服器及工作站"), "1 Monolithic"
    if "geforce" in nl or "rtx" in nl or "gtx" in nl:
        series = "GeForce RTX" if "rtx" in nl else "GeForce GTX"
        plat = "移動平台" if any(k in nl for k in ["laptop", "mobile", "max-q"]) else "個人電腦"
        return series, plat, "1 Monolithic"
    return "NVIDIA GPU", "個人電腦", "1 Monolithic"

def fmt_mhz(val):
    if not val: return None
    s = str(val).strip()
    return s if "hz" in s.lower() else f"{s} MHz"

def parse_nv_gpu_row(r):
    name = pick(r, "name", "model", "gpuname", "title")
    if not name or any(k in name.lower() for k in ["spark", "n1x", "gb10", "grace", "tegra"]): return None, None
    if not any(k in name.lower() for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b100", "b200", "a100", "v100"]): return None, None
    if not name.lower().startswith("nvidia"): name = f"NVIDIA {name}"
    series, plat, mod = detect_nv_gpu_meta(name)
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'memtype')} {pick(r, 'memoryclockmhz', 'memoryspeed')}")
    bus = parse_int(pick(r, "memorybusbits", "memorybus", "buswidth"))
    item = new_item(
        type="GPU", brand="NVIDIA", series=series, name=name,
        architecture=pick(r, "architecture", "generation"), codename=pick(r, "codename", "gpu"),
        cores=parse_int(pick(r, "shadingunits", "shaders", "cudacores")),
        boost_clock=fmt_mhz(pick(r, "boostclockmhz", "boostclock")), base_clock=fmt_mhz(pick(r, "baseclockmhz", "baseclock")),
        l2_cache=pick(r, "l2cache"), tdp=pick(r, "thermaldesignpowerw", "tdp"),
        process=pick(r, "processsize", "process", "foundry"), socket=pick(r, "powerconnectors", "powerconnector"),
        pcie=pick(r, "businterface", "pcie"), vram=parse_int(pick(r, "memorysizegb", "memorysize", "vram")),
        bus_width=f"{bus}-bit" if bus else None, memory_type=mtype, max_memory_speed=mspd,
        has_igpu=False, module=mod, platform=plat
    )
    bw_raw = pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth")
    if bw_raw: item["_bw"] = float(re.sub(r"[^\d.]", "", bw_raw) or 0)
    return norm_key(name), item
# ======== [1/2] 解析邏輯結束 ========


# ======== [2/2] NVIDIA GPU GitHub 與 Wikipedia 動態抓取 (輸出 cache_gpu_nvidia.json) ========
def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                if isinstance(r, dict):
                    k, item = parse_nv_gpu_row(r)
                    if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass
    for page in ["List of Nvidia graphics processing units", "GeForce 40 series", "GeForce 50 series"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b((?:GeForce\s+(?:RTX|GTX)|Quadro\s+RTX|RTX\s+(?:PRO\s+)?[A-Z]?\d{4}|Tesla\s+[A-Z]\d+|H100|H200|B100|B200|A100|L40S?)[^|]{0,28})", txt, re.I)
                if not m_mod: continue
                mname = "NVIDIA " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                if any(x in mname.lower() for x in ["spark", "n1x", "gb10", "grace", "tegra"]): continue
                series, plat, mod = detect_nv_gpu_meta(mname)
                m_sh = re.search(r"\b(\d{3,5})\s*:\s*\d{2,4}\s*:\s*\d{2,4}\b", txt)
                clks = sorted([int(x) for x in re.findall(r"\b(\d{3,4})\s*MHz\b", txt, re.I) if 300 <= int(x) <= 3500])
                m_vram, m_bus, m_tdp, m_bw = re.search(r"(\d{1,3})\s*GB\s*(GDDR\dX?|HBM\dE?)", txt, re.I), re.search(r"(\d{2,4})[-\s]*bit", txt, re.I), re.search(r"(\d{2,3})\s*W\b", txt), re.search(r"(\d{2,4}(?:\.\d+)?)\s*GB/s", txt, re.I)
                item = new_item(
                    type="GPU", brand="NVIDIA", series=series, name=mname, cores=int(m_sh.group(1)) if m_sh else None,
                    base_clock=f"{clks[0]} MHz" if clks else None, boost_clock=f"{clks[-1]} MHz" if len(clks) > 1 else None,
                    vram=int(m_vram.group(1)) if m_vram else None, bus_width=f"{m_bus.group(1)}-bit" if m_bus else None,
                    memory_type=m_vram.group(2).upper() if m_vram else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None, module=mod, platform=plat
                )
                if m_bw: item["_bw"] = float(m_bw.group(1))
                merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception: pass
    with open("cache_gpu_nvidia.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_gpu_nvidia.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
