import csv, io, json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick, parse_mem_max

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/ampere-cpus.csv", "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                name = pick(r, "name", "model", "processorname", "cpuname")
                if not name or not any(k in name.lower() for k in ["nvidia", "grace", "tegra", "gb10", "orin", "thor"]): continue
                max_mem, mtype, mspd, bw = parse_mem_max(r)
                merge_item(store, norm_key(name), {"name": name, "cores": pick(r, "cores", "totalcores"), "threads": pick(r, "threads", "totalthreads"), "baseclock": pick(r, "baseclock", "clock"), "boostclock": pick(r, "boostclock", "maxturbofrequency"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": pick(r, "l3cache", "totall3cache", "cache"), "tdp": pick(r, "tdp", "defaulttdp"), "codename": pick(r, "codename", "architecture"), "maxmemory": max_mem, "memorytype": mtype, "memoryspeed": mspd, "bandwidth": bw}, source="GitHub")
        except Exception: pass

    for q in ["Nvidia Grace", "Project Digits GB10", "Nvidia Tegra", "Nvidia Vera CPU"]:
        try:
            s_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srlimit": 2, "format": "json"}))
            for hit in json.loads(fetch_text(s_url, timeout=15)).get("query", {}).get("search", []):
                p_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": hit["title"], "prop": "wikitext", "format": "json"}))
                wt = json.loads(fetch_text(p_url, timeout=15)).get("parse", {}).get("wikitext", {}).get("*", "")
                for row_raw in re.split(r'\n\|-', wt):
                    txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
                    m_mod = re.search(r'\b((?:Nvidia\s+)?(?:Grace|Vera|GB10|N1X?|Tegra\s+[A-Z0-9]+|Orin|Thor)[^|]{0,25})', txt, re.I)
                    if not m_mod: continue
                    mname = re.sub(r'\s+', ' ', m_mod.group(1)).strip()
                    if not mname.lower().startswith("nvidia"): mname = "NVIDIA " + mname
                    m_cores, m_bw = re.search(r'(\d{1,3})\s*(?:×\s*)?(?:cores?|Neoverse|Cortex)', txt, re.I), re.search(r'(\d{2,4}(?:\.\d+)?)\s*GB/s', txt, re.I)
                    m_tdp, m_mem = re.search(r'(\d{2,3})\s*W\b', txt), re.search(r'\b(LPDDR\dX?)\b', txt, re.I)
                    if m_cores or m_bw:
                        merge_item(store, norm_key(mname), {"name": mname, "cores": m_cores.group(1) if m_cores else "", "codename": "ARM Neoverse / Blackwell", "memorytype": m_mem.group(1).upper() if m_mem else "", "bandwidth": m_bw.group(1) if m_bw else "", "tdp": m_tdp.group(1) if m_tdp else ""}, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_nvidia.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_nvidia.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
