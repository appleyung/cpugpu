# ======== [1/2] Intel ARK 原始 CSV 多同名欄位精準萃取與記憶體分代解析 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, parse_int, parse_cap_gb, parse_mem_max, classify_platform, merge_item

def detect_intel_series(name):
    nl = name.lower()
    if "xeon" in nl or re.search(r"\bpentium\s+d\d{4}\b", nl): return "Xeon"
    if "core ultra" in nl: return "Core Ultra"
    if "core 2" in nl: return "Core 2"
    if re.search(r"\bcore\s+(?:i[3579]|[3579]|m[357]?)\b", nl): return "Core i"
    if "pentium" in nl: return "Pentium"
    return "Celeron" if "celeron" in nl else "Intel CPU"

def col_val(row, hmap, *keys):
    for k in keys:
        for idx in hmap.get(re.sub(r"[^a-z0-9]", "", k.lower()), []):
            if idx < len(row) and row[idx] and row[idx].strip() not in ("", "-", "N/A", "None"):
                return row[idx].strip()
    return None

def parse_intel_mem_pairs(raw_mem):
    if not raw_mem: return None, None
    pairs = re.findall(r"(LP?DDR\d[X]?|GDDR\d[X]?|HBM\d?[E]?)\s*[-:]?\s*(\d{3,5}\s*(?:MT/s|MHz))", raw_mem, re.I)
    if pairs:
        seen, types, fulls = set(), [], []
        for t, s in pairs:
            tu, su = t.upper(), re.sub(r"\s+", " ", s.strip())
            if (tu, su) not in seen:
                seen.add((tu, su)); fulls.append(f"{tu} {su}")
                if tu not in types: types.append(tu)
        return " / ".join(types), " / ".join(fulls)
    return parse_mem_max(raw_mem)

def parse_intel_ark_row(row, hmap):
    raw_name = col_val(row, hmap, "cpuname", "name", "model") or (row[1].strip() if len(row) > 1 else None)
    if not raw_name: return None, None
    name = re.sub(r"\s+(?:Extreme\s+Edition|Processors?(?:\s*\([^)]*\))?)\b", "", re.sub(r"[®™]", "", raw_name), flags=re.I)
    name = re.sub(r"\b(Core\s+(?:Ultra\s+[3579]|i[3579]))\s+(\d{3,5}[A-Z0-9]*)\b", r"\1-\2", re.sub(r"\s+", " ", name)).strip()
    if not name.lower().startswith("intel"): name = f"Intel {name}"
    sk, seg = col_val(row, hmap, "socketssupported", "cpusocket", "socket"), col_val(row, hmap, "verticalsegment")
    arch = re.sub(r"^Products\s+formerly\s+", "", col_val(row, hmap, "codename", "microarchitecture") or "", flags=re.I).strip() or None
    cores, threads = parse_int(col_val(row, hmap, "totalcores", "corecount")), parse_int(col_val(row, hmap, "totalthreads", "threadcount"))
    b_clk = col_val(row, hmap, "processorbasefrequency", "performancecorebasefrequency", "clockspeed")
    t_clk = col_val(row, hmap, "maxturbofrequency", "performancecoremaxturbofrequency", "clockspeedmax")
    l3 = re.sub(r"\s*Intel.*Cache.*$", "", col_val(row, hmap, "cache", "totall3cache") or "", flags=re.I).strip() or None
    if l3 and l3.isdigit(): l3 = f"{round(int(l3)/1024, 2):g} MB"
    mtype, mspd = parse_intel_mem_pairs(f"{col_val(row, hmap, 'memorytypes') or ''} {col_val(row, hmap, 'maximummemoryspeed') or ''}")
    ig_m = re.sub(r"[®™]", "", col_val(row, hmap, "gpuname", "graphicsname", "processorgraphicsmodelid") or "").strip() or None
    if ig_m and any(x in ig_m.lower() for x in ["none", "n/a", "discrete"]): ig_m = None
    pcie_rev, pcie_ln = col_val(row, hmap, "pciexpressrevision", "microprocessorpcierevision"), col_val(row, hmap, "maxofpciexpresslanes")
    return norm_key(name), new_item(
        type="CPU", brand="Intel", series=detect_intel_series(name), name=name, architecture=arch,
        isa="x86-64" if "64" in (col_val(row, hmap, "instructionset") or "") else None, cores=cores, threads=threads or cores,
        boost_clock=t_clk, base_clock=b_clk, l2_cache=col_val(row, hmap, "totall2cache"), l3_cache=l3,
        tdp=col_val(row, hmap, "tdp", "processorbasepower"), process=col_val(row, hmap, "lithography", "cpulithography"), socket=sk,
        tjmax=col_val(row, hmap, "tjunction", "maxoperatingtemperature"), pcie=f"PCIe {pcie_rev}" + (f" x{pcie_ln}" if pcie_ln else "") if pcie_rev else None,
        max_ram=parse_cap_gb(col_val(row, hmap, "maxmemorysizedependentonmemorytype", "maxmem")), memory_type=mtype, max_memory_speed=mspd,
        bandwidth=col_val(row, hmap, "maxmemorybandwidth"), has_igpu=bool(ig_m), igpu_model=ig_m,
        igpu_cores=parse_int(col_val(row, hmap, "xecores", "executionunits")), igpu_clock=col_val(row, hmap, "graphicsmaxdynamicfrequency"),
        module="1 Monolithic" if cores else None, platform=classify_platform(name, seg, sk)
    )
# ======== [1/2] Intel ARK CSV 解析器結束 ========


# ======== [2/2] 執行 GitHub Intel ARK CSV 與 Wikipedia 雙重動態抓取 ========
def clean_wt(raw):
    s = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>", " ", raw, flags=re.S)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r" \1 ", s)
    return re.sub(r"\{\{[^{}|]+\|([^{}]+)\}\}|\{\{|\}\}|'''|''", r" \1 ", s)

def parse_intel_wt_row(row_raw, page_ctx):
    txt = clean_wt(re.sub(r"\n\s*\|", " | ", row_raw).replace("||", " | "))
    m = re.search(r"\b((?:Core\s+2\s+(?:Duo|Quad|Extreme)|Pentium(?:\s+Dual-Core|\s+D)?|Celeron(?:\s+D)?|Core\s+i[3579]|Core\s+Ultra\s+[3579]|Xeon(?:\s+(?:Platinum|Gold|Silver|Bronze|W|D|E|6))?)[-\s]+[A-Z0-9-]{3,12}|i[3579]-\d{4,5}[A-Z0-9]{0,4})\b", txt, re.I)
    if not m: return None, None
    raw_n = re.sub(r"\s+", " ", m.group(1)).strip()
    mname = ("Intel Core " if raw_n.lower().startswith("i") else "Intel ") + raw_n
    m2, m1 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    cores, threads = (int(m2.group(1)) + int(m2.group(2)), int(m2.group(3))) if m2 else ((int(m1.group(1)), int(m1.group(2))) if m1 else (None, None))
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    caches, m_tdp = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{1,3})\s*W\b", txt)
    return norm_key(mname), new_item(
        type="CPU", brand="Intel", series=detect_intel_series(mname), name=mname, cores=cores, threads=threads,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        l3_cache=caches[-1] if caches else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None, platform=classify_platform(mname, page_ctx[:200])
    )

def run():
    store, gh, wp, pages = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"]), set()
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            rd = csv.reader(io.StringIO(fetch_text(build_url(gh, p), timeout=30)))
            hdr, hmap = next(rd, []), {}
            for i, h in enumerate(hdr): hmap.setdefault(re.sub(r"[^a-z0-9]", "", h.lower()), []).append(i)
            for row in rd:
                if not row or "intel" not in " ".join(row[:4]).lower(): continue
                k, item = parse_intel_ark_row(row, hmap)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass
    for params in [{"list": "allpages", "apprefix": "List of Intel", "apfilterredir": "nonredirects", "aplimit": 200}, {"list": "search", "srnamespace": "10", "srsearch": "Intel Core GHz", "srlimit": 50}]:
        try:
            res = json.loads(fetch_text(build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "format": "json", **params})), timeout=15)).get("query", {})
            for h in (res.get("allpages") or res.get("search") or []): pages.add(h["title"])
        except Exception: pass
    for page in sorted(pages):
        try:
            wt = json.loads(fetch_text(build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"})), timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for sec in re.split(r"(?=\n===+)", wt):
                ctx = clean_wt(sec[:900])
                for row_raw in re.split(r"\n\|-", sec):
                    k, item = parse_intel_wt_row(row_raw, ctx)
                    if k: merge_item(store, k, item, source="Wikipedia")
        except Exception: pass
    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
