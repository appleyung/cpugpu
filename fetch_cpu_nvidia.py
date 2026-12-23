# ==================== [1/3] fetch_cpu_nvidia.py: Wikipedia 表格與 Infobox 解析器 ====================
import csv, json, os, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, pick, parse_int,
    preserve_cap, fmt_freq, parse_dual_memory, parse_die_layout, merge_item
)

def build_nv_cpu_item(mname, raw_txt, d1=None, d2=None):
    m2 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\b", raw_txt)
    m_c = re.search(r"\b(\d{1,3})\s*(?:cores?|x925|v9)\b", raw_txt, re.I)
    cores = (int(m2.group(1)) + int(m2.group(2))) if m2 else (int(m_c.group(1)) if m_c else None)
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", raw_txt, re.I) if 1.0 <= float(x) <= 5.5])
    m_tdp = re.search(r"\b(\d{2,3})\s*W\b", raw_txt)
    m_cap = re.search(r"\b(\d{2,4}\s*GB|\d+(?:\.\d+)?\s*TB)\b", raw_txt, re.I)
    m_gpu = re.search(r"\b(\d{3,4})\s*(?:CUDA|cores|shaders)\b", raw_txt, re.I)
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(raw_txt)
    is_srv = any(k in mname.lower() for k in ["grace", "vera"])
    has_ig = not is_srv or "gb10" in mname.lower()
    return new_item(
        type="CPU", brand="NVIDIA", series="Grace / Vera" if is_srv else "DGX Spark / Tegra", name=mname,
        architecture="ARM Neoverse V2" if is_srv else "ARMv9 (Cortex-X925)", isa="ARM64",
        die_layout=d1 or "1 Monolithic", die_layout2=d2, cores=cores, threads=cores,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        tdp=f"{m_tdp.group(1)} W" if m_tdp else None, max_ram=preserve_cap(m_cap.group(1)) if m_cap else None,
        memory_type=m1_t or "LPDDR5X", max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        has_igpu=has_ig, igpu_model="NVIDIA Blackwell GPU" if has_ig else None,
        igpu_cores=f"{m_gpu.group(1)} (CUDA)" if m_gpu else None,
        platform="伺服器及工作站" if is_srv else "移動平台"
    )

def parse_nv_cpu_wt(wt, store):
    for sec in re.split(r"\n===+", wt):
        ctx = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", sec[:900])
        d1, d2 = parse_die_layout(ctx)
        for row_raw in re.split(r"\n\|-", sec):
            txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
            m_mod = re.search(r"\b((?:Grace|Vera|GB10|N1X|N1)\b[^|]{0,24})", txt, re.I)
            if m_mod:
                raw_n = re.sub(r"\s+", " ", m_mod.group(1)).strip()
                mname = raw_n if raw_n.lower().startswith("nvidia") else f"NVIDIA {raw_n}"
                merge_item(store, norm_key(mname), build_nv_cpu_item(mname, f"{txt} {ctx}", d1, d2), source="Wikipedia")
# ==================== [1/3] fetch_cpu_nvidia.py 結束 ====================

# ==================== [2/3] fetch_cpu_nvidia.py: GitHub 與本機 source/ 快照備援 ====================
def parse_nv_cpu_dict(r, store, src):
    nm = str(pick(r, "name", "model", "title") or "")
    if not any(k in nm.lower() for k in ["grace", "vera", "spark", "n1x", "gb10"]):
        return
    base_n = nm if nm.lower().startswith("nvidia") else f"NVIDIA {nm}"
    if "gb10" in nm.lower():
        base_n = "NVIDIA GB10"
    elif "n1x" in nm.lower():
        base_n = "NVIDIA N1X"
    is_srv = any(k in base_n.lower() for k in ["grace", "vera"])
    m_c = re.search(r"\b(\d{3,4})\s*-\s*core\b", nm, re.I)
    sh_cnt = int(m_c.group(1)) if m_c else parse_int(pick(r, "shadingunits", "cudacores", "igpucores"))
    cores = parse_int(pick(r, "cpucores", "cores"))
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(f"{pick(r, 'memorytype') or ''} {pick(r, 'memoryspeed', 'maxmemoryspeed') or ''}")
    it = new_item(
        type="CPU", brand="NVIDIA", series="Grace / Vera" if is_srv else "DGX Spark / Tegra", name=base_n,
        architecture=pick(r, "architecture") or ("ARM Neoverse V2" if is_srv else "ARMv9 (Cortex-X925)"),
        isa="ARM64", die_layout=pick(r, "dielayout") or "1 Monolithic", cores=cores, threads=cores,
        base_clock=fmt_freq(pick(r, "baseclockmhz", "baseclock"), "MHz"),
        boost_clock=fmt_freq(pick(r, "boostclockmhz", "boostclock"), "MHz"),
        tdp=pick(r, "tdp", "thermaldesignpowerw"), max_ram=preserve_cap(pick(r, "maxram", "memorysizegb", "vram")),
        memory_type=m1_t or "LPDDR5X", max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        has_igpu=not is_srv or "gb10" in base_n.lower(), igpu_model="NVIDIA Blackwell GPU" if (not is_srv or "gb10" in base_n.lower()) else None,
        igpu_cores=f"{sh_cnt} (CUDA)" if sh_cnt else None, platform="伺服器及工作站" if is_srv else "移動平台"
    )
    merge_item(store, norm_key(base_n), it, source=src)

def load_local_nv_backup(store):
    for fn in ["source/nvidia-cpus.csv", "source/nvidia-cpus.json", "source/cpus.csv"]:
        if not os.path.exists(fn):
            continue
        try:
            with open(fn, "r", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f)) if fn.endswith(".csv") else json.load(f)
            for r in (rows if isinstance(rows, list) else []):
                if isinstance(r, dict):
                    parse_nv_cpu_dict(r, store, "GitHub")
        except Exception:
            pass
# ==================== [2/3] fetch_cpu_nvidia.py 結束 ====================

# ==================== [3/3] fetch_cpu_nvidia.py: 主執行流程與 cache_cpu_nvidia.json 匯出 ====================
def run():
    gh = ".".join(["raw", "githubusercontent", "com"])
    store, wp = {}, ".".join(["en", "wikipedia", "org"])
    pages = {"Nvidia Grace", "Nvidia DGX", "Tegra", "Project Digits"}
    for q in ['"Nvidia Grace" cores', '"GB10" Nvidia Blackwell', '"N1X" Nvidia ARM', '"Grace Hopper" Nvidia']:
        try:
            su = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srlimit": 6, "format": "json"}))
            for h in json.loads(fetch_text(su, timeout=15)).get("query", {}).get("search", []):
                pages.add(h["title"])
        except Exception:
            pass
    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_nv_cpu_wt(wt, store)
            if any(k in page.lower() for k in ["grace", "digits", "gb10"]):
                m_title = re.search(r"\b(Nvidia\s+(?:Grace|GB10|N1X)[^(\n]{0,20})", page, re.I)
                if m_title:
                    clean_t = re.sub(r"\s+", " ", m_title.group(1)).strip().replace("Nvidia", "NVIDIA")
                    merge_item(store, norm_key(clean_t), build_nv_cpu_item(clean_t, wt), source="Wikipedia")
        except Exception:
            pass
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("gpus") or list(data.values()))):
                if isinstance(r, dict):
                    parse_nv_cpu_dict(r, store, "GitHub")
        except Exception:
            pass
    if not store:
        load_local_nv_backup(store)
    with open("cache_cpu_nvidia.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_nvidia.json SCHEMA_58 合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [3/3] fetch_cpu_nvidia.py 結束 ====================

