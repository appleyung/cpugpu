# ==================== [1/3] fetch_cpu_intel.py: 系列判定與基礎欄位萃取 ====================
import csv, io, json, os, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, parse_int, preserve_cap, fmt_freq,
    build_core_layout, parse_dual_memory, parse_dual_pcie, parse_die_layout,
    classify_platform, normalize_unlocked, merge_item, clean_val
)

def detect_intel_series(name):
    nl = name.lower()
    if "xeon" in nl or re.search(r"\bpentium\s+d\d{4}\b", nl):
        return "Xeon"
    if "core ultra" in nl:
        return "Core Ultra"
    if "core 2" in nl:
        return "Core 2"
    if re.search(r"\bcore\s+(?:i[3579]|[3579]|m[357]?)\b", nl):
        return "Core i"
    if "pentium" in nl:
        return "Pentium"
    return "Celeron" if "celeron" in nl else "Intel CPU"

def col_val(row, hmap, *keys):
    for k in keys:
        for idx in hmap.get(re.sub(r"[^a-z0-9]", "", k.lower()), []):
            if idx < len(row) and row[idx] and row[idx].strip() not in ("", "-", "N/A", "None"):
                return row[idx].strip()
    return None
# ==================== [1/3] fetch_cpu_intel.py 結束 ====================

# ==================== [2/3] fetch_cpu_intel.py: Intel ARK CSV 58 欄精準映射 ====================
def parse_intel_ark_row(row, hmap):
    raw_name = col_val(row, hmap, "cpuname", "name", "model") or (row[1].strip() if len(row) > 1 else None)
    if not raw_name:
        return None, None
    name = re.sub(r"\s+(?:Extreme\s+Edition|Processors?(?:\s*\([^)]*\))?)\b", "", re.sub(r"[®™]", "", raw_name), flags=re.I)
    name = re.sub(r"\b(Core\s+(?:Ultra\s+[3579]|i[3579]))\s+(\d{3,5}[A-Z0-9]*)\b", r"\1-\2", re.sub(r"\s+", " ", name)).strip()
    if not name.lower().startswith("intel"):
        name = f"Intel {name}"
    sk, seg = col_val(row, hmap, "socketssupported", "cpusocket", "socket"), col_val(row, hmap, "verticalsegment")
    cores = parse_int(col_val(row, hmap, "totalcores", "corecount"))
    p_c = parse_int(col_val(row, hmap, "ofperformancecores"))
    e_c = parse_int(col_val(row, hmap, "ofefficientcores"))
    lp_c = parse_int(col_val(row, hmap, "oflowpowerefficientcores"))
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(col_val(row, hmap, "memorytypes"), col_val(row, hmap, "maximummemoryspeed"))
    pcie1, pcie2 = parse_dual_pcie(col_val(row, hmap, "pciexpressrevision", "microprocessorpcierevision"))
    ig_m = clean_val(col_val(row, hmap, "gpuname", "graphicsname", "processorgraphicsmodelid"))
    if ig_m and any(x in ig_m.lower() for x in ["none", "n/a", "discrete"]):
        ig_m = None
    xe_c, eu_c = parse_int(col_val(row, hmap, "xecores")), parse_int(col_val(row, hmap, "executionunits"))
    ig_cores = f"{xe_c} Xe-cores" if xe_c else (f"{eu_c} EUs" if eu_c else None)
    npu_raw = parse_int(col_val(row, hmap, "npupeaktopsint8", "npupeaktops"))
    return norm_key(name), new_item(
        type="CPU", brand="Intel", series=detect_intel_series(name), name=name, platform=classify_platform(name, seg, sk),
        architecture=clean_val(col_val(row, hmap, "microarchitecture")), isa="x86-64" if "64" in (col_val(row, hmap, "instructionset") or "") else None,
        codename=clean_val(col_val(row, hmap, "codename")), cores=cores, p_cores=p_c, e_cores=e_c, lp_cores=lp_c,
        core_layout=build_core_layout(p_c, e_c, lp_c), threads=parse_int(col_val(row, hmap, "totalthreads", "threadcount")) or cores,
        boost_clock=fmt_freq(col_val(row, hmap, "maxturbofrequency", "performancecoremaxturbofrequency", "clockspeedmax"), "GHz"),
        base_clock=fmt_freq(col_val(row, hmap, "processorbasefrequency", "performancecorebasefrequency", "clockspeed"), "GHz"),
        l2_cache=preserve_cap(col_val(row, hmap, "totall2cache")), l3_cache=preserve_cap(col_val(row, hmap, "cache", "totall3cache")),
        socket=clean_val(sk), process=clean_val(col_val(row, hmap, "lithography", "cpulithography")),
        pcie=pcie1, pcie2=pcie2, pcie_lanes=parse_int(col_val(row, hmap, "maxofpciexpresslanes")),
        tdp=clean_val(col_val(row, hmap, "processorbasepower", "tdp")), max_turbo_power=clean_val(col_val(row, hmap, "maximumturbopower")),
        tjmax=clean_val(col_val(row, hmap, "tjunction", "maxoperatingtemperature")),
        unlocked=normalize_unlocked(col_val(row, hmap, "unlocked"), name), launch_date=clean_val(col_val(row, hmap, "launchdate")),
        max_ram=preserve_cap(col_val(row, hmap, "maxmemorysizedependentonmemorytype", "maxmem")),
        memory_channels=parse_int(col_val(row, hmap, "maxofmemorychannels")),
        memory_type=m1_t, max_memory_speed=m1_s, memory_type2=m2_t, max_memory_speed2=m2_s,
        bandwidth=clean_val(col_val(row, hmap, "maxmemorybandwidth")), has_igpu=bool(ig_m), igpu_model=ig_m, igpu_cores=ig_cores,
        igpu_clock=fmt_freq(col_val(row, hmap, "graphicsbasefrequency"), "MHz"),
        igpu_maxclock=fmt_freq(col_val(row, hmap, "graphicsmaxdynamicfrequency"), "GHz"), npu_ai=f"{npu_raw} TOPS" if npu_raw else None
    )
# ==================== [2/3] fetch_cpu_intel.py 結束 ====================

# ==================== [3/3] fetch_cpu_intel.py: 線上優先 + 本機快照與 Wikipedia 補全 ====================
def parse_intel_wt_row(row_raw, page_ctx):
    txt = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>|\[\[|\]\]|\{\{|\}\}|'''|''", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
    m = re.search(r"\b((?:Core\s+2\s+(?:Duo|Quad|Extreme)|Pentium(?:\s+Dual-Core|\s+D)?|Celeron(?:\s+D)?|Core\s+i[3579]|Core\s+Ultra\s+[3579]|Xeon(?:\s+(?:Platinum|Gold|Silver|Bronze|W|D|E|6))?)[-\s]+[A-Z0-9-]{3,12}|i[3579]-\d{4,5}[A-Z0-9]{0,4})\b", txt, re.I)
    if not m:
        return None, None
    raw_n = re.sub(r"\s+", " ", m.group(1)).strip()
    mname = ("Intel Core " if raw_n.lower().startswith("i") else "Intel ") + raw_n
    m2, m1 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    p_c, e_c = (int(m2.group(1)), int(m2.group(2))) if m2 else (None, None)
    cores, threads = (p_c + e_c, int(m2.group(3))) if m2 else ((int(m1.group(1)), int(m1.group(2))) if m1 else (None, None))
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    caches, m_tdp = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{1,3})\s*W\b", txt)
    d1, d2 = parse_die_layout(f"{txt} {page_ctx}")
    return norm_key(mname), new_item(
        type="CPU", brand="Intel", series=detect_intel_series(mname), name=mname, die_layout=d1, die_layout2=d2,
        cores=cores, p_cores=p_c, e_cores=e_c, core_layout=build_core_layout(p_c, e_c, 0), threads=threads,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        l3_cache=preserve_cap(caches[-1]) if caches else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None, platform=classify_platform(mname, page_ctx[:200])
    )

def run():
    gh = ".".join(["raw", "githubusercontent", "com"])
    store, wp, pages, csv_texts = {}, ".".join(["en", "wikipedia", "org"]), set(), []
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            t = fetch_text(build_url(gh, p), timeout=30)
            if t and not t.lstrip().startswith("<"):
                csv_texts.append(t)
        except Exception:
            pass
    if not csv_texts and os.path.exists("source/intel-cpus.csv"):
        csv_texts.append(open("source/intel-cpus.csv", "r", encoding="utf-8-sig", errors="ignore").read())
    for txt in csv_texts:
        rd = csv.reader(io.StringIO(txt))
        hdr, hmap = next(rd, []), {}
        for i, h in enumerate(hdr):
            hmap.setdefault(re.sub(r"[^a-z0-9]", "", h.lower()), []).append(i)
        for row in rd:
            if row and "intel" in " ".join(row[:4]).lower():
                k, item = parse_intel_ark_row(row, hmap)
                if k:
                    merge_item(store, k, item, source="GitHub")
    for params in [{"list": "allpages", "apprefix": "List of Intel", "apfilterredir": "nonredirects", "aplimit": 200}, {"list": "search", "srnamespace": "10", "srsearch": "Intel Core GHz", "srlimit": 50}]:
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
                    k, item = parse_intel_wt_row(row_raw, ctx)
                    if k:
                        merge_item(store, k, item, source="Wikipedia")
        except Exception:
            pass
    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json SCHEMA_58 合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [3/3] fetch_cpu_intel.py 結束 ====================
