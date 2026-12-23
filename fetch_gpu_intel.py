# ==================== [1/2] fetch_gpu_intel.py: Intel GPU 58 欄解析器 ====================
import json, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, pick, parse_int,
    preserve_cap, fmt_freq, parse_dual_memory, parse_dual_pcie, merge_item
)

def detect_intel_gpu_meta(name):
    nl = name.lower()
    if "data center" in nl or "max " in nl or "flex " in nl:
        return "Data Center GPU", "伺服器及工作站", "2 Compute Tile", "Xe-Link / EMIB"
    if "pro " in nl:
        return "Arc Pro", "伺服器及工作站", "1 Monolithic", None
    plat = "移動平台" if re.search(r"\b[ab]\d{3}m\b", nl) else "個人電腦"
    return "Arc", plat, "1 Monolithic", None

def parse_intel_gpu_row(r):
    name = pick(r, "name", "model", "gpuname", "title")
    if not name or not any(k in str(name).lower() for k in ["intel", "arc ", "data center gpu"]):
        return None, None
    name = str(name).strip()
    if not name.lower().startswith("intel"):
        name = f"Intel {name}"
    series, plat, d1, d2 = detect_intel_gpu_meta(name)
    m_str = f"{pick(r, 'memorytype', 'memtype') or ''} {fmt_freq(pick(r, 'memoryclockmhz', 'memoryspeed'), 'MHz') or ''}".strip()
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(m_str)
    pcie1, pcie2 = parse_dual_pcie(str(pick(r, "businterface", "pcie") or ""))
    bus, xe = parse_int(pick(r, "memorybusbits", "memorybus", "buswidth")), parse_int(pick(r, "xecores", "shadingunits", "shaders"))
    tops = parse_int(pick(r, "int8tops", "aitops"))
    item = new_item(
        type="GPU", brand="Intel", series=series, name=name, platform=plat,
        architecture=pick(r, "architecture", "generation"), codename=pick(r, "codename", "gpu"),
        die_layout=d1, die_layout2=d2, l2_cache=preserve_cap(pick(r, "l2cache")),
        process=pick(r, "processsize", "process", "foundry"), socket=pick(r, "powerconnectors", "powerconnector"),
        pcie=pcie1, pcie2=pcie2, pcie_lanes=16 if pcie1 and "pcie" in pcie1.lower() else None,
        tdp=pick(r, "thermaldesignpowerw", "tdp"), launch_date=pick(r, "releasedate", "launchdate"),
        memory_type=m1_t, max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        bus_width=f"{bus}-bit" if bus else None, bandwidth=pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth"),
        vram=preserve_cap(pick(r, "memorysizegb", "memorysize", "vram")), has_igpu=False,
        igpu_cores=f"{xe} (Xe-cores)" if xe else None,
        igpu_clock=fmt_freq(pick(r, "baseclockmhz", "baseclock"), "MHz"),
        igpu_maxclock=fmt_freq(pick(r, "boostclockmhz", "boostclock"), "MHz"),
        npu_ai=f"{tops} TOPS" if tops else None
    )
    return norm_key(name), item
# ==================== [1/2] fetch_gpu_intel.py 結束 ====================

# ==================== [2/2] fetch_gpu_intel.py: GitHub 與 Wikipedia 多頁面合成 ====================
def run():
    gh = ".".join(["raw", "githubusercontent", "com"])
    store, wp = {}, ".".join(["en", "wikipedia", "org"])
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                try:
                    if isinstance(r, dict):
                        k, item = parse_intel_gpu_row(r)
                        if k:
                            merge_item(store, k, item, source="GitHub")
                except Exception:
                    pass
        except Exception:
            pass
    for page in ["Intel Arc", "List of Intel graphics processing units", "Intel Xe"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b(Arc\s+(?:Pro\s+)?[AB]\d{3}[A-Z0-9]*|Data Center GPU[^|]{2,20})", txt, re.I)
                if not m_mod:
                    continue
                mname = "Intel " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                series, plat, d1, d2 = detect_intel_gpu_meta(mname)
                m_sh = re.search(r"\b(\d{1,3})\s*(?:Xe|cores)\b|\b(\d{2,5})\s*:\s*\d{2,4}\s*:\s*\d{2,4}\b", txt, re.I)
                clks = sorted([int(x) for x in re.findall(r"\b(\d{3,4})\s*MHz\b", txt, re.I) if 300 <= int(x) <= 3500])
                m_vram, m_bus = re.search(r"(\d{1,3})\s*GB\s*(GDDR\d|HBM\dE?)", txt, re.I), re.search(r"(\d{2,4})[-\s]*bit", txt, re.I)
                m_tdp, m_bw = re.search(r"(\d{2,3})\s*W\b", txt), re.search(r"(\d{2,4}(?:\.\d+)?)\s*GB/s", txt, re.I)
                sh_val = (m_sh.group(1) + " (Xe-cores)") if (m_sh and m_sh.group(1)) else ((m_sh.group(2) + " (Shading)") if m_sh else None)
                item = new_item(
                    type="GPU", brand="Intel", series=series, name=mname, platform=plat, die_layout=d1, die_layout2=d2,
                    vram=f"{m_vram.group(1)}GB" if m_vram else None, bus_width=f"{m_bus.group(1)}-bit" if m_bus else None,
                    memory_type=m_vram.group(2).upper() if m_vram else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None,
                    bandwidth=f"{m_bw.group(1)} GB/s" if m_bw else None, has_igpu=False, igpu_cores=sh_val,
                    igpu_clock=f"{clks[0]} MHz" if clks else None, igpu_maxclock=f"{clks[-1]} MHz" if len(clks) > 1 else None
                )
                merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception:
            pass
    with open("cache_gpu_intel.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_gpu_intel.json SCHEMA_58 合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [2/2] fetch_gpu_intel.py 結束 ====================

