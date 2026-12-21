import csv, io, json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick, parse_mem_max

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/intel.csv", "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                name = pick(r, "name", "model", "processorname", "cpuname")
                if not name or not any(k in name.lower() for k in ["intel", "core", "xeon"]): continue
                arch = re.sub(r'^products\s+formerly\s+', '', pick(r, "codename", "microarchitecture", "architecture"), flags=re.I)
                is_tile = any(k in (name + " " + arch).lower() for k in ["core ultra", "arrow lake", "meteor lake", "lunar lake", "granite rapids", "sierra forest"])
                tile = "1 Compute Tile" if (is_tile and "xeon" not in name.lower()) else ("Multi-Compute Tile" if is_tile else "")
                max_mem, mtype, mspd, bw = parse_mem_max(r)
                merge_item(store, norm_key(name), {"name": name, "cores": pick(r, "totalcores", "numberofcores", "cores"), "threads": pick(r, "totalthreads", "numberofthreads", "threads"), "tile": tile, "baseclock": pick(r, "processorbasefrequency", "baseclock", "clock"), "boostclock": pick(r, "maxturbofrequency", "boostclock"), "l1cache": pick(r, "l1cache", "totall1cache"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": pick(r, "cache", "l3cache", "totall3cache"), "tdp": pick(r, "processorbasepower", "tdp"), "socket": pick(r, "socketsupported", "socket"), "codename": arch, "pcie": pick(r, "pciexpressrevision", "maxpciexpresslanes", "pcie"), "igpu": pick(r, "processographics", "graphics"), "maxmemory": max_mem, "memorytype": mtype, "memoryspeed": mspd, "bandwidth": bw}, source="GitHub")
        except Exception: pass

    for page in ["List of Intel Core processors", "Arrow Lake (microarchitecture)"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r'\n\|-', wt):
                txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r'\b(Core\s+(?:Ultra\s+\d|i[3579])[-\s]+\d{3,5}[A-Z0-9]*)\b', txt, re.I)
                if not m_mod: continue
                mname = "Intel " + re.sub(r'\s+', ' ', m_mod.group(1)).strip()
                m_ct, m_clk, m_tdp = re.search(r'(\d{1,2})\s*\((\d{1,2})\)', txt), re.findall(r'(\d+\.\d+)\s*(?:GHz)?', txt), re.search(r'(\d{2,3})\s*W\b', txt)
                tile = "1 Compute Tile" if "ultra" in mname.lower() else ""
                merge_item(store, norm_key(mname), {"name": mname, "cores": m_ct.group(1) if m_ct else "", "threads": m_ct.group(2) if m_ct else "", "tile": tile, "baseclock": f"{m_clk[0]} GHz" if len(m_clk) >= 1 else "", "boostclock": f"{m_clk[1]} GHz" if len(m_clk) >= 2 else "", "tdp": m_tdp.group(1) if m_tdp else ""}, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
