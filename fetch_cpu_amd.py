# ==================== [1/3] fetch_cpu_amd.py: 系列判定與欄位萃取工具 ====================
import csv, io, json, os, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, parse_int, preserve_cap, fmt_freq,
    parse_dual_memory, parse_dual_pcie, parse_die_layout,
    classify_platform, normalize_unlocked, merge_item, clean_val
)

def detect_amd_series(name, fam=""):
    s = f"{name} {fam}".lower()
    if "threadripper" in s:
        return "Threadripper"
    if "epyc" in s:
        return "EPYC"
    if "ryzen" in s:
        return "Ryzen"
    if "athlon" in s:
        return "Athlon"
    if "fx" in s:
        return "FX"
    return "Sempron" if "sempron" in s else "AMD CPU"

def col_val(row, hmap, *keys):
    for k in keys:
        for idx in hmap.get(re.sub(r"[^a-z0-9]", "", k.lower()), []):
            if idx < len(row) and row[idx] and row[idx].strip() not in ("", "-", "N/A", "None"):
                return row[idx].strip()
    return None
# ==================== [1/3] fetch_cpu_amd.py 結束 ====================

# ==================== [2/3] fetch_cpu_amd.py: AMD CSV 58 欄精準映射 (iGPU 獨立分欄) ====================
def parse_amd_csv_row(row, hmap):
    raw_name = col_val(row, hmap, "name", "model")
    if not raw_name:
        return None, None
    clean_n = re.sub(r"\s+(?:Processor|APU|Desktop|Mobile|Server|Workstation)(?:\s+with\s+.*)?$", "", re.sub(r"[®™]", "", raw_name), flags=re.I)
    clean_n = re.sub(r"\s+with\s+Radeon.*$", "", clean_n, flags=re.I).strip()
    if not clean_n.lower().startswith("amd"):
        clean_n = f"AMD {clean_n}"
    fam, sk = col_val(row, hmap, "family"), col_val(row, hmap, "cpusocket", "socket")
    plat_hint = f"{col_val(row, hmap, 'formfactor') or ''} {col_val(row, hmap, 'platform') or ''}"
    cores = parse_int(col_val(row, hmap, "ofcpucores", "cores"))
    threads = parse_int(col_val(row, hmap, "ofthreads", "threads")) or cores
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(col_val(row, hmap, "systemmemorytype"), col_val(row, hmap, "systemmemoryspecification"))
    pcie1, pcie2 = parse_dual_pcie(col_val(row, hmap, "pciexpressversion"))
    ig_m = clean_val(col_val(row, hmap, "graphicsmodel"))
    if ig_m and any(x in ig_m.lower() for x in ["discrete", "none", "n/a", "not available"]):
        ig_m = None
    ig_cu = parse_int(col_val(row, hmap, "graphicscorecount"))
    ig_cores = f"{ig_cu} CUs" if ig_cu else None
    ig_base = fmt_freq(col_val(row, hmap, "graphicsbasefrequency"), "MHz")
    ig_max = fmt_freq(col_val(row, hmap, "graphicsboostfrequency", "graphicsfrequency"), "MHz")
    npu_raw = clean_val(col_val(row, hmap, "amdryzenai", "npupeaktops"))
    npu_m = re.search(r"(\d+(?:\.\d+)?)\s*TOPS", npu_raw or "", re.I)
    return norm_key(clean_n), new_item(
        type="CPU", brand="AMD", series=detect_amd_series(clean_n, fam), name=clean_n, platform=classify_platform(clean_n, plat_hint, sk),
        architecture=clean_val(col_val(row, hmap, "architecture", "microarchitecture")), isa="x86-64",
        codename=clean_val(col_val(row, hmap, "formercodename", "codename")), cores=cores, threads=threads,
        boost_clock=fmt_freq(col_val(row, hmap, "maxboostclock"), "GHz"), base_clock=fmt_freq(col_val(row, hmap, "baseclock"), "GHz"),
        l1_cache=preserve_cap(col_val(row, hmap, "l1cache")), l2_cache=preserve_cap(col_val(row, hmap, "l2cache")),
        l3_cache=preserve_cap(col_val(row, hmap, "l3cache")), socket=clean_val(sk),
        process=clean_val(col_val(row, hmap, "processortechnologyforcpucores")), pcie=pcie1, pcie2=pcie2,
        pcie_lanes=parse_int(col_val(row, hmap, "pcielanes")), tdp=clean_val(col_val(row, hmap, "defaulttdp", "defaultcpupower")),
        max_turbo_power=clean_val(col_val(row, hmap, "amdconfigurabletdpctdp", "ctdp")),
        tjmax=clean_val(col_val(row, hmap, "maxoperatingtemperaturetjmax")),
        unlocked=normalize_unlocked(col_val(row, hmap, "unlockedforoverclocking", "unlocked"), clean_n),
        launch_date=clean_val(col_val(row, hmap, "launchdate")), max_ram=preserve_cap(col_val(row, hmap, "maxmemory")),
        memory_channels=parse_int(col_val(row, hmap, "memorychannels")),
        memory_type=m1_t, max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        bandwidth=clean_val(col_val(row, hmap, "persocketmembw")), has_igpu=bool(ig_m), igpu_model=ig_m,
        igpu_cores=ig_cores, igpu_clock=ig_base, igpu_maxclock=ig_max, npu_ai=f"{npu_m.group(1)} TOPS" if npu_m else None
    )
# ==================== [2/3] fetch_cpu_amd.py 結束 ====================

# ==================== [3/3] fetch_cpu_amd.py: 線上優先 + 本機快照與 Wikipedia 補全 ====================
def parse_amd_wt_row(row_raw, page_ctx):
    txt = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>|\[\[|\]\]|\{\{|\}\}|'''|''", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
    m = re.search(r"\b((?:Ryzen(?:\s+(?:AI\s+)?(?:9|7|5|3|Threadripper(?:\s+PRO)?))?|EPYC|Athlon|FX|Sempron)[-\s]+[A-Z0-9-]{3,14})\b", txt, re.I)
    if not m:
        return None, None
    mname = "AMD " + re.sub(r"\s+", " ", m.group(1)).strip()
    m2, m1 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    cores, threads = (int(m2.group(1)) + int(m2.group(2)), int(m2.group(3))) if m2 else ((int(m1.group(1)), int(m1.group(2))) if m1 else (None, None))
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    caches, m_tdp = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{1,3})\s*W\b", txt)
    d1, d2 = parse_die_layout(f"{txt} {page_ctx}")
    return norm_key(mname), new_item(
        type="CPU", brand="AMD", series=detect_amd_series(mname), name=mname, die_layout=d1, die_layout2=d2,
        cores=cores, threads=threads, base_clock=f"{clks[0]} GHz" if clks else None,
        boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        l3_cache=preserve_cap(caches[-1]) if caches else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None,
        platform=classify_platform(mname, page_ctx[:200])
    )

def run():
    store, gh, wp, pages, csv_texts = {}, "https://githubusercontent.com", "en.wikipedia.org", set(), []
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            t = fetch_text(build_url(gh, p), timeout=30)
            if t and not t.lstrip().startswith("<"):
                csv_texts.append(t)
        except Exception:
            pass
    if not csv_texts and os.path.exists("source/amd-cpus.csv"):
        csv_texts.append(open("source/amd-cpus.csv", "r", encoding="utf-8-sig", errors="ignore").read())
    for txt in csv_texts:
        rd = csv.reader(io.StringIO(txt))
        hdr, hmap = next(rd, []), {}
        for i, h in enumerate(hdr):
            hmap.setdefault(re.sub(r"[^a-z0-9]", "", h.lower()), []).append(i)
        for row in rd:
            if row and re.search(r"\b(amd|ryzen|epyc|threadripper|athlon|sempron|fx)\b", " ".join(row[:4]), re.I):
                k, item = parse_amd_csv_row(row, hmap)
                if k:
                    merge_item(store, k, item, source="GitHub")
    for params in [{"list": "allpages", "apprefix": "List of AMD", "apfilterredir": "nonredirects", "aplimit": 200}, {"list": "search", "srnamespace": "10", "srsearch": "AMD Ryzen GHz", "srlimit": 50}]:
        try:
            res = json.loads(fetch_text(build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "format": "json", **params})), timeout=15)).get("query", {})
            for h in (res.get("allpages") or res.get("search") or []):
                pages.add(h["title"])
        except Exception:
            pass
    for page in sorted(pages):
        try:
            wt = json.loads(fetch_text(build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"})), timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for sec in re.split(r"(?=\n===+)", wt):
                ctx = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{|\}\}", " ", sec[:900])
                for row_raw in re.split(r"\n\|-", sec):
                    k, item = parse_amd_wt_row(row_raw, ctx)
                    if k:
                        merge_item(store, k, item, source="Wikipedia")
        except Exception:
            pass
    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json SCHEMA_58 合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [3/3] fetch_cpu_amd.py 結束 ====================

