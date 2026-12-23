# ======== [1/2] AMD 官方 CSV 多欄位精準萃取與系列判定器 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, parse_int, parse_mem_max, classify_platform, merge_item

def detect_amd_series(name, fam=""):
    s = f"{name} {fam}".lower()
    if "threadripper" in s: return "Threadripper"
    if "epyc" in s: return "EPYC"
    if "ryzen" in s: return "Ryzen"
    if "athlon" in s: return "Athlon"
    if "fx" in s: return "FX"
    return "Sempron" if "sempron" in s else "AMD CPU"

def col_val(row, hmap, *keys):
    for k in keys:
        for idx in hmap.get(re.sub(r"[^a-z0-9]", "", k.lower()), []):
            if idx < len(row) and row[idx] and row[idx].strip() not in ("", "-", "N/A", "None"):
                return row[idx].strip()
    return None

def parse_amd_csv_row(row, hmap):
    raw_name = col_val(row, hmap, "name", "model")
    if not raw_name: return None, None
    clean_n = re.sub(r"\s+(?:Processor|APU|Desktop|Mobile|Server|Workstation)(?:\s+with\s+.*)?$", "", re.sub(r"[®™]", "", raw_name), flags=re.I)
    clean_n = re.sub(r"\s+with\s+Radeon.*$", "", clean_n, flags=re.I).strip()
    if not clean_n.lower().startswith("amd"): clean_n = f"AMD {clean_n}"
    fam, sk = col_val(row, hmap, "family"), col_val(row, hmap, "cpusocket", "socket")
    plat_hint = f"{col_val(row, hmap, 'formfactor') or ''} {col_val(row, hmap, 'platform') or ''}"
    cores, threads = parse_int(col_val(row, hmap, "ofcpucores", "cores")), parse_int(col_val(row, hmap, "ofthreads", "threads"))
    m_raw = f"{col_val(row, hmap, 'systemmemorytype') or ''} {col_val(row, hmap, 'systemmemoryspecification') or ''}"
    mtype, mspd = parse_mem_max(m_raw)
    ig_m = re.sub(r"[®™]", "", col_val(row, hmap, "graphicsmodel") or "").strip() or None
    if ig_m and any(x in ig_m.lower() for x in ["discrete", "none", "n/a", "not available"]): ig_m = None
    pcie_v, pcie_l = re.sub(r"[®™]", "", col_val(row, hmap, "pciexpressversion") or "").strip(), col_val(row, hmap, "pcielanes")
    pcie_str = (pcie_v if re.search(r"pcie", pcie_v, re.I) else f"PCIe {pcie_v}") + (f" x{pcie_l}" if pcie_l else "") if pcie_v else None
    codename = col_val(row, hmap, "formercodename", "codename")
    return norm_key(clean_n), new_item(
        type="CPU", brand="AMD", series=detect_amd_series(clean_n, fam), name=clean_n, architecture=codename,
        isa="x86-64", cores=cores, threads=threads or cores, boost_clock=col_val(row, hmap, "maxboostclock"), base_clock=col_val(row, hmap, "baseclock"),
        l1_cache=col_val(row, hmap, "l1cache"), l2_cache=col_val(row, hmap, "l2cache"), l3_cache=col_val(row, hmap, "l3cache"),
        tdp=col_val(row, hmap, "defaulttdp", "defaultcpupower"), process=col_val(row, hmap, "processortechnologyforcpucores"),
        socket=sk, tjmax=col_val(row, hmap, "maxoperatingtemperaturetjmax"), pcie=pcie_str,
        memory_type=mtype, max_memory_speed=mspd, bandwidth=col_val(row, hmap, "persocketmembw"),
        has_igpu=bool(ig_m), igpu_model=ig_m, igpu_cores=parse_int(col_val(row, hmap, "graphicscorecount")),
        igpu_clock=col_val(row, hmap, "graphicsfrequency", "graphicsboostfrequency"), platform=classify_platform(clean_n, plat_hint, sk)
    )
# ======== [1/2] AMD 官方 CSV 解析器結束 ========


# ======== [2/2] 執行 GitHub AMD CSV 與 Wikipedia 動態抓取合成 ========
def clean_wt(raw):
    s = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>", " ", raw, flags=re.S)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r" \1 ", s)
    return re.sub(r"\{\{[^{}|]+\|([^{}]+)\}\}|\{\{|\}\}|'''|''", r" \1 ", s)

def parse_amd_wt_row(row_raw, page_ctx):
    txt = clean_wt(re.sub(r"\n\s*\|", " | ", row_raw).replace("||", " | "))
    m = re.search(r"\b((?:Ryzen(?:\s+(?:AI\s+)?(?:9|7|5|3|Threadripper(?:\s+PRO)?))?|EPYC|Athlon|FX|Sempron)[-\s]+[A-Z0-9-]{3,14})\b", txt, re.I)
    if not m: return None, None
    mname = "AMD " + re.sub(r"\s+", " ", m.group(1)).strip()
    m2, m1 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    cores, threads = (int(m2.group(1)) + int(m2.group(2)), int(m2.group(3))) if m2 else ((int(m1.group(1)), int(m1.group(2))) if m1 else (None, None))
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    caches, m_tdp = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{1,3})\s*W\b", txt)
    return norm_key(mname), new_item(
        type="CPU", brand="AMD", series=detect_amd_series(mname), name=mname, cores=cores, threads=threads,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        l3_cache=caches[-1] if caches else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None, platform=classify_platform(mname, page_ctx[:200])
    )

def run():
    store, gh, wp, pages = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"]), set()
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            rd = csv.reader(io.StringIO(fetch_text(build_url(gh, p), timeout=30)))
            hdr, hmap = next(rd, []), {}
            for i, h in enumerate(hdr): hmap.setdefault(re.sub(r"[^a-z0-9]", "", h.lower()), []).append(i)
            for row in rd:
                if not row or not re.search(r"\b(amd|ryzen|epyc|threadripper|athlon|sempron|fx)\b", " ".join(row[:4]), re.I): continue
                k, item = parse_amd_csv_row(row, hmap)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass
    for params in [{"list": "allpages", "apprefix": "List of AMD", "apfilterredir": "nonredirects", "aplimit": 200}, {"list": "search", "srnamespace": "10", "srsearch": "AMD Ryzen GHz", "srlimit": 50}]:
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
                    k, item = parse_amd_wt_row(row_raw, ctx)
                    if k: merge_item(store, k, item, source="Wikipedia")
        except Exception: pass
    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
