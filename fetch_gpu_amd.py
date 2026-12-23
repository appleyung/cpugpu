# ==================== [1/2] fetch_gpu_amd.py: AMD GPU 58 欄解析器 ====================
import json, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, pick, parse_int,
    preserve_cap, fmt_freq, parse_dual_memory, parse_dual_pcie, merge_item
)

def detect_amd_gpu_meta(name, arch):
    nl, al = name.lower(), (arch or "").lower()
    if "instinct" in nl:
        series, plat = "Instinct", "伺服器及工作站"
    elif "pro" in nl or "firepro" in nl:
        series, plat = "Radeon PRO", "伺服器及工作站"
    elif "rx" in nl:
        series, plat = "Radeon RX", ("移動平台" if re.search(r"\b\d{4}(m|s|xtm)\b", nl) else "個人電腦")
    else:
        series, plat = "Radeon", ("移動平台" if re.search(r"\b\d{4}m\b", nl) else "個人電腦")
    if any(k in al for k in ["rdna 3", "cdna 3", "navi 31", "navi 32"]):
        return series, plat, "1 GCD", "MCD"
    return series, plat, "1 Monolithic", None

def parse_amd_gpu_row(r):
    name = pick(r, "name", "model", "gpuname", "title")
    if not name or not any(k in str(name).lower() for k in ["amd", "radeon", "rx ", "vega", "instinct", "firepro"]):
        return None, None
    name = str(name).strip()
    if not name.lower().startswith("amd"):
        name = f"AMD {name}"
    arch, code = pick(r, "architecture", "generation"), pick(r, "codename", "gpu")
    series, plat, d1, d2 = detect_amd_gpu_meta(name, f"{arch or ''} {code or ''}")
    m_str = f"{pick(r, 'memorytype', 'memtype') or ''} {fmt_freq(pick(r, 'memoryclockmhz', 'memoryspeed'), 'MHz') or ''}".strip()
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(m_str)
    pcie1, pcie2 = parse_dual_pcie(str(pick(r, "businterface", "pcie") or ""))
    bus, sh = parse_int(pick(r, "memorybusbits", "memorybus", "buswidth")), parse_int(pick(r, "shadingunits", "shaders", "streamprocessors"))
    tops = parse_int(pick(r, "int8tops", "aitops"))
    item = new_item(
        type="GPU", brand="AMD", series=series, name=name, platform=plat,
        architecture=arch, codename=code, die_layout=d1, die_layout2=d2,
        l2_cache=preserve_cap(pick(r, "l2cache")), l3_cache=preserve_cap(pick(r, "l3cache", "infinitycache")),
        process=pick(r, "processsize", "process", "foundry"), socket=pick(r, "powerconnectors", "powerconnector"),
        pcie=pcie1, pcie2=pcie2, pcie_lanes=16 if pcie1 and "pcie" in pcie1.lower() else None,
        tdp=pick(r, "thermaldesignpowerw", "tdp"), launch_date=pick(r, "releasedate", "launchdate"),
        memory_type=m1_t, max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        bus_width=f"{bus}-bit" if bus else None, bandwidth=pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth"),
        vram=preserve_cap(pick(r, "memorysizegb", "memorysize", "vram")), has_igpu=False,
        igpu_cores=f"{sh} (Stream)" if sh else None,
        igpu_clock=fmt_freq(pick(r, "baseclockmhz", "baseclock"), "MHz"),
        igpu_maxclock=fmt_freq(pick(r, "boostclockmhz", "boostclock"), "MHz"),
        npu_ai=f"{tops} TOPS" if tops else None
    )
    return norm_key(name), item
# ==================== [1/2] fetch_gpu_amd.py 結束 ====================

# ==================== [2/2] fetch_gpu_amd.py: GitHub 與 Wikipedia 多頁面合成 ====================
def run():
    gh = ".".join(["raw", "githubusercontent", "com"])
    store, wp = {}, ".".join(["en", "wikipedia", "org"])
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                try:
                    if isinstance(r, dict):
                        k, item = parse_amd_gpu_row(r)
                        if k:
                            merge_item(store, k, item, source="GitHub")
                except Exception:
                    pass
        except Exception:
            pass
    for page in ["List of AMD graphics processing units", "Radeon RX 6000 series", "Radeon RX 7000 series", "Radeon RX 9000 series", "AMD Instinct"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b((?:Radeon\s+(?:RX|PRO|VII|R\d)|Instinct\s+MI)[^|]{2,28})", txt, re.I)
                if not m_mod:
                    continue
                mname = "AMD " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                series, plat, d1, d2 = detect_amd_gpu_meta(mname, "")
                m_sh = re.search(r"\b(\d{3,5})\s*:\s*\d{2,4}\s*:\s*\d{2,4}\b", txt)
                clks = sorted([int(x) for x in re.findall(r"\b(\d{3,4})\s*MHz\b", txt, re.I) if 300 <= int(x) <= 3500])
                m_vram, m_bus = re.search(r"(\d{1,3})\s*GB\s*(GDDR\dX?|HBM\dE?)", txt, re.I), re.search(r"(\d{2,4})[-\s]*bit", txt, re.I)
                m_tdp, m_bw = re.search(r"(\d{2,3})\s*W\b", txt), re.search(r"(\d{2,4}(?:\.\d+)?)\s*GB/s", txt, re.I)
                item = new_item(
                    type="GPU", brand="AMD", series=series, name=mname, platform=plat, die_layout=d1, die_layout2=d2,
                    vram=f"{m_vram.group(1)}GB" if m_vram else None, bus_width=f"{m_bus.group(1)}-bit" if m_bus else None,
                    memory_type=m_vram.group(2).upper() if m_vram else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None,
                    bandwidth=f"{m_bw.group(1)} GB/s" if m_bw else None, has_igpu=False,
                    igpu_cores=f"{m_sh.group(1)} (Stream)" if m_sh else None,
                    igpu_clock=f"{clks[0]} MHz" if clks else None, igpu_maxclock=f"{clks[-1]} MHz" if len(clks) > 1 else None
                )
                merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception:
            pass
    with open("cache_gpu_amd.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_gpu_amd.json SCHEMA_58 合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [2/2] fetch_gpu_amd.py 結束 ====================

