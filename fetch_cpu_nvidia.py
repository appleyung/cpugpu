import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_mem_max, merge_item

def detect_nv_meta(name):
    nl = name.lower()
    if "grace" in nl or "vera" in nl: return "Grace / Vera", "伺服器"
    if "gb10" in nl or "digits" in nl or "n1" in nl: return "Project DIGITS / N1", "個人電腦"
    if "thor" in nl or "orin" in nl or "tegra" in nl: return "Tegra / Drive", "移動平台"
    return "NVIDIA CPU", "伺服器"

def parse_nv_row(r):
    name = pick(r, "name", "model", "processorname", "cpuname")
    if not name or not any(k in name.lower() for k in ["nvidia", "grace", "vera", "tegra", "gb10", "n1x", "orin", "thor"]): return None, None
    if not name.lower().startswith("nvidia"): name = f"NVIDIA {name}"
    series, plat = detect_nv_meta(name)
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'memory')} {pick(r, 'memoryspeed', 'maxmemoryspeed')}")
    return norm_key(name), new_item(
        type="CPU", brand="NVIDIA", series=series, name=name,
        architecture=pick(r, "architecture", "microarchitecture"), codename=pick(r, "codename"),
        cores=parse_int(pick(r, "cores", "totalcores")), threads=parse_int(pick(r, "threads", "totalthreads")),
        boost_clock=pick(r, "boostclock", "maxturbofrequency"), base_clock=pick(r, "baseclock", "clock"),
        l2_cache=pick(r, "l2cache", "totall2cache"), l3_cache=pick(r, "l3cache", "totall3cache", "cache"),
        tdp=pick(r, "tdp", "defaulttdp"), process=pick(r, "process", "lithography"),
        memory_type=mtype, max_memory_speed=mspd, has_igpu=("gb10" in name.lower() or "tegra" in name.lower()),
        module="1 Superchip" if "superchip" in name.lower() else "1 Monolithic", platform=plat
    )


def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/ampere-cpus.csv", "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                k, item = parse_nv_row(r)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass

    for q in ["Nvidia Grace", "Project Digits GB10", "Nvidia Tegra", "Nvidia Vera CPU"]:
        try:
            s_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srlimit": 2, "format": "json"}))
            for hit in json.loads(fetch_text(s_url, timeout=15)).get("query", {}).get("search", []):
                p_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": hit["title"], "prop": "wikitext", "format": "json"}))
                wt = json.loads(fetch_text(p_url, timeout=15)).get("parse", {}).get("wikitext", {}).get("*", "")
                for row_raw in re.split(r"\n\|-", wt):
                    txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                    m_mod = re.search(r"\b((?:Nvidia\s+)?(?:Grace|Vera|GB10|N1X?|Tegra\s+[A-Z0-9]+|Orin|Thor)[^|]{0,25})", txt, re.I)
                    if not m_mod: continue
                    mname = re.sub(r"\s+", " ", m_mod.group(1)).strip()
                    if not mname.lower().startswith("nvidia"): mname = "NVIDIA " + mname
                    series, plat = detect_nv_meta(mname)
                    m_cores, m_tdp = re.search(r"(\d{1,3})\s*(?:×\s*)?(?:cores?|Neoverse|Cortex)", txt, re.I), re.search(r"(\d{2,3})\s*W\b", txt)
                    mtype, mspd = parse_mem_max(txt)
                    if m_cores or mtype or m_tdp:
                        item = new_item(
                            type="CPU", brand="NVIDIA", series=series, name=mname,
                            architecture="ARM Neoverse / Blackwell", cores=int(m_cores.group(1)) if m_cores else None,
                            tdp=f"{m_tdp.group(1)} W" if m_tdp else None, memory_type=mtype, max_memory_speed=mspd,
                            has_igpu=("gb10" in mname.lower() or "tegra" in mname.lower()), platform=plat
                        )
                        merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_nvidia.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_nvidia.json 33 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
