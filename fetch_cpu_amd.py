import csv, io, json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick, parse_mem_max

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    try:
        raw = fetch_text(build_url(gh, "/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv"))
        for r in csv.DictReader(io.StringIO(raw)):
            name = pick(r, "name", "model", "processorname")
            if not name: continue
            cores, threads = pick(r, "ofcpucores", "numberofcores", "cores"), pick(r, "ofthreads", "numberofthreads", "threads")
            arch, l3 = pick(r, "codename", "microarchitecture", "architecture", "family"), pick(r, "l3cache", "totall3cache", "cache")
            cn = int(re.sub(r'[^\d]', '', cores) or 0)
            dense = any(k in (name + " " + arch).lower() for k in ["bergamo", "siena", "dense", "4c", "5c"])
            ccd = str(max(1, (cn + (15 if dense else 7)) // (16 if dense else 8))) if (cn > 0 and not re.search(r'\d{4}(g|ge|hs|hx|h|u)\b', name.lower())) else ""
            max_mem, mtype, mspd, bw = parse_mem_max(r)
            pv, pl = pick(r, "pciexpressversion", "pcie"), pick(r, "nativepcielanestotalusable", "pcielanes")
            merge_item(store, norm_key(name), {"name": name, "cores": cores, "threads": threads, "ccd": ccd, "baseclock": pick(r, "baseclock", "clock"), "boostclock": pick(r, "boostclock", "maxboostclock"), "l1cache": pick(r, "l1cache", "totall1cache"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": l3, "tdp": pick(r, "defaulttdp", "tdp"), "socket": pick(r, "cpusocket", "socket"), "codename": arch, "pcie": f"{pv} ({pl})" if (pv and pl) else (pv or pl), "igpu": pick(r, "graphicsmodel", "graphics"), "maxmemory": max_mem, "memorytype": mtype, "memoryspeed": mspd, "bandwidth": bw}, source="GitHub")
    except Exception as e: print(f"AMD GitHub 略過: {e}")

    for page in ["List of AMD Ryzen processors", "List of AMD EPYC processors"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r'\n\|-', wt):
                txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r'\b((?:Ryzen|EPYC|Threadripper)[^|]{3,35})', txt, re.I)
                if not m_mod: continue
                mname = "AMD " + re.sub(r'\s+', ' ', m_mod.group(1)).strip()
                m_ct, m_ccd = re.search(r'(\d{1,3})\s*\((\d{1,3})\)', txt), re.search(r'(\d+)\s*[×x]\s*(?:CCD|\d+)', txt, re.I)
                m_clk, m_tdp = re.findall(r'(\d+\.\d+)\s*(?:GHz)?', txt), re.search(r'(\d{2,3})\s*W\b', txt)
                merge_item(store, norm_key(mname), {"name": mname, "cores": m_ct.group(1) if m_ct else "", "threads": m_ct.group(2) if m_ct else "", "ccd": m_ccd.group(1) if m_ccd else "", "baseclock": f"{m_clk[0]} GHz" if len(m_clk) >= 1 else "", "boostclock": f"{m_clk[1]} GHz" if len(m_clk) >= 2 else "", "tdp": m_tdp.group(1) if m_tdp else ""}, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
