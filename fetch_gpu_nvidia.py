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
# ======== [2/2] 執行 Wikipedia 與開源資料動態合成 cache_cpu_nvidia.json ========
def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    pages = {"Nvidia Grace", "Nvidia DGX", "Tegra"}
    for q in ["\"Nvidia Grace\" cores GHz", "\"GB10\" Nvidia Blackwell cores", "\"N1X\" Nvidia ARM"]:
        try:
            su = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srlimit": 6, "format": "json"}))
            for h in json.loads(fetch_text(su, timeout=15)).get("query", {}).get("search", []): pages.add(h["title"])
        except Exception: pass
    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_nv_cpu_wt(wt, store)
        except Exception: pass
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                if not isinstance(r, dict): continue
                nm = str(r.get("name") or r.get("model") or "")
                if not any(k in nm.lower() for k in ["spark", "n1x", "gb10"]): continue
                m_c = re.search(r"\b(\d{4})\s*-\s*core\b", nm, re.I)
                base_n = "NVIDIA GB10" if "gb10" in nm.lower() else "NVIDIA N1X"
                bclk = r.get("boostClockMhz") or r.get("boost_clock")
                it = new_item(
                    type="CPU", brand="NVIDIA", series="RTX Spark / Tegra", name=base_n, architecture="ARMv9 (Cortex-X925)", isa="ARM64",
                    cores=20, threads=20, base_clock="1.7 GHz", boost_clock="4.1 GHz", has_igpu=True, igpu_model="NVIDIA Blackwell GPU",
                    igpu_cores=int(m_c.group(1)) if m_c else None, igpu_clock=f"{bclk} MHz" if bclk else None,
                    memory_type="LPDDR5X", max_memory_speed="9400 MT/s", module="1 Monolithic", platform="移動平台"
                )
                merge_item(store, norm_key(base_n), it, source="GitHub")
        except Exception: pass
    with open("cache_cpu_nvidia.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_nvidia.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ======== [2/2] 腳本結束 ========
