# ======== [1/2] NVIDIA ARM CPU/SoC (Grace/Vera/GB10/N1X) 動態解析器 ========
import json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, parse_cap_gb, parse_mem_max, merge_item

def parse_nv_cpu_wt(wt, store):
    for sec in re.split(r"\n===+", wt):
        ctx = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", sec[:900])
        for row_raw in re.split(r"\n\|-", sec):
            txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
            m_mod = re.search(r"\b((?:Grace|Vera|GB10|N1X|N1)\b[^|]{0,24})", txt, re.I)
            if not m_mod: continue
            raw_n = re.sub(r"\s+", " ", m_mod.group(1)).strip()
            mname = raw_n if raw_n.lower().startswith("nvidia") else f"NVIDIA {raw_n}"
            m2 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\b", txt)
            m_c = re.search(r"\b(\d{1,3})\s*(?:cores?|x925|v9)\b", txt, re.I)
            cores = (int(m2.group(1)) + int(m2.group(2))) if m2 else (int(m_c.group(1)) if m_c else None)
            clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 1.0 <= float(x) <= 5.5])
            m_tdp = re.search(r"\b(\d{2,3})\s*W\b", txt)
            m_cap = re.search(r"\b(\d{2,4}\s*GB|\d+(?:\.\d+)?\s*TB)\b", f"{txt} {ctx}", re.I)
            m_gpu = re.search(r"\b(\d{3,4})\s*(?:CUDA|cores|shaders)\b", txt, re.I)
            mtype, mspd = parse_mem_max(f"{txt} {ctx}")
            is_srv = any(k in mname.lower() for k in ["grace", "vera"])
            has_ig = not is_srv or "gb10" in mname.lower()
            it = new_item(
                type="CPU", brand="NVIDIA", series="Grace / Vera" if is_srv else "RTX Spark / Tegra", name=mname,
                architecture="ARM Neoverse V2" if is_srv else "ARMv9 (Cortex-X925)", isa="ARM64",
                cores=cores, threads=cores, base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
                tdp=f"{m_tdp.group(1)} W" if m_tdp else None, max_ram=parse_cap_gb(m_cap.group(1)) if m_cap else None,
                memory_type=mtype or "LPDDR5X", max_memory_speed=mspd, has_igpu=has_ig,
                igpu_model="NVIDIA Blackwell GPU" if has_ig else None, igpu_cores=int(m_gpu.group(1)) if m_gpu else None,
                module="1 Monolithic", platform="伺服器及工作站" if is_srv else "移動平台"
            )
            merge_item(store, norm_key(mname), it, source="Wikipedia")
# ======== [1/2] NVIDIA ARM CPU 解析器結束 ========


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
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                if not isinstance(r, dict): continue
                nm = str(r.get("name") or r.get("model") or "")
                if not any(k in nm.lower() for k in ["spark", "n1x", "gb10"]): continue
                m_c = re.search(r"\b(\d{4})\s*-\s*core\b", nm, re.I)
                base_n = "NVIDIA GB10" if "gb10" in nm.lower() else "NVIDIA N1X"
                bclk, base_c = r.get("boostClockMhz") or r.get("boost_clock"), r.get("baseClockMhz") or r.get("base_clock")
                mtype, mspd = parse_mem_max(f"{r.get('memoryType','')} {r.get('memorySpeed','')}")
                it = new_item(
                    type="CPU", brand="NVIDIA", series="RTX Spark / Tegra", name=base_n, architecture=r.get("architecture"), isa="ARM64",
                    cores=parse_int(r.get("cpuCores")), threads=parse_int(r.get("cpuCores")),
                    base_clock=f"{base_c} MHz" if base_c else None, boost_clock=f"{bclk} MHz" if bclk else None,
                    has_igpu=True, igpu_model="NVIDIA Blackwell GPU", igpu_cores=int(m_c.group(1)) if m_c else parse_int(r.get("shadingUnits")),
                    igpu_clock=f"{bclk} MHz" if bclk else None, max_ram=parse_int(r.get("memorySizeGb") or r.get("vram")),
                    memory_type=mtype, max_memory_speed=mspd, module="1 Monolithic", platform="移動平台"
                )
                merge_item(store, norm_key(base_n), it, source="GitHub")
        except Exception: pass
    with open("cache_cpu_nvidia.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_nvidia.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ======== [2/2] 腳本結束 ========
