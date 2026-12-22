import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_mem_max, merge_item

def detect_intel_meta(name, arch):
    nl, al = name.lower(), (arch or "").lower()
    if "xeon" in nl: series = "Xeon"
    elif "core ultra" in nl: series = "Core Ultra"
    elif re.search(r"\bcore\s+i[3579]\b", nl): series = "Core"
    elif "pentium" in nl: series = "Pentium"
    elif "celeron" in nl: series = "Celeron"
    else: series = "Intel CPU"

    if "xeon" in nl: plat = "伺服器"
    elif re.search(r"\b\d{3,5}(hx|hk|h|p|u|v|y|m)\b", nl): plat = "移動平台"
    else: plat = "個人電腦"

    is_tile = any(k in f"{nl} {al}" for k in ["core ultra", "arrow lake", "meteor lake", "lunar lake", "panther lake", "granite rapids", "sierra forest"])
    mod = ("Multi-Compute Tile" if "xeon" in nl else "1 Compute Tile") if is_tile else "1 Monolithic"
    return series, plat, mod

def parse_intel_row(r):
    name = pick(r, "name", "model", "processorname", "cpuname")
    if not name or not any(k in name.lower() for k in ["intel", "core", "xeon", "pentium", "celeron"]): return None, None
    arch = re.sub(r"^products\s+formerly\s+", "", pick(r, "codename", "microarchitecture", "architecture") or "", flags=re.I) or None
    series, plat, mod = detect_intel_meta(name, arch)
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'supportedmemory')} {pick(r, 'memoryspeed', 'maxmemoryspeed')}")
    ig_m = re.sub(r"\(.*?\)", "", pick(r, "processographics", "graphics") or "").strip() or None
    return norm_key(name), new_item(
        type="CPU", brand="Intel", series=series, name=name, architecture=pick(r, "microarchitecture", "architecture"),
        codename=arch, cores=parse_int(pick(r, "totalcores", "numberofcores", "cores")),
        threads=parse_int(pick(r, "totalthreads", "numberofthreads", "threads")),
        boost_clock=pick(r, "maxturbofrequency", "boostclock"), base_clock=pick(r, "processorbasefrequency", "baseclock", "clock"),
        l1_cache=pick(r, "l1cache", "totall1cache"), l2_cache=pick(r, "l2cache", "totall2cache"),
        l3_cache=pick(r, "cache", "l3cache", "totall3cache"), tdp=pick(r, "processorbasepower", "tdp"),
        process=pick(r, "lithography", "process", "manufacturingprocess"), socket=pick(r, "socketsupported", "socket"),
        tjmax=pick(r, "tjunction", "tjmax", "maxtemp"), pcie=pick(r, "pciexpressrevision", "maxpciexpresslanes", "pcie"),
        memory_type=mtype, max_memory_speed=mspd, has_igpu=bool(ig_m), igpu_model=ig_m,
        igpu_cores=parse_int(pick(r, "executionunits", "xecores", "gpucores")),
        igpu_clock=pick(r, "graphicsmaxdynamicfrequency", "gpuclock"), module=mod, platform=plat
    )


def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    csvs = [
        "/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv",
        "/felixsteinke/cpu-spec-dataset/main/dataset/intel.csv",
        "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"
    ]
    for p in csvs:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                k, item = parse_intel_row(r)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass

    for page in ["List of Intel Core processors", "List of Intel Core Ultra processors", "Arrow Lake (microarchitecture)", "Lunar Lake"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b(Core\s+(?:Ultra\s+\d|i[3579])[-\s]+\d{3,5}[A-Z0-9]*)\b", txt, re.I)
                if not m_mod: continue
                mname = "Intel " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                series, plat, mod = detect_intel_meta(mname, "")
                m_ct, m_clk, m_tdp = re.search(r"(\d{1,2})\s*\((\d{1,2})\)", txt), re.findall(r"(\d+\.\d+)\s*(?:GHz)?", txt), re.search(r"(\d{2,3})\s*W\b", txt)
                item = new_item(
                    type="CPU", brand="Intel", series=series, name=mname,
                    cores=int(m_ct.group(1)) if m_ct else None, threads=int(m_ct.group(2)) if m_ct else None,
                    boost_clock=f"{m_clk[1]} GHz" if len(m_clk) >= 2 else None,
                    base_clock=f"{m_clk[0]} GHz" if len(m_clk) >= 1 else None,
                    tdp=f"{m_tdp.group(1)} W" if m_tdp else None, module=mod, platform=plat
                )
                merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json 33 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()


