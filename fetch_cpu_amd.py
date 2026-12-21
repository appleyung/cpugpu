import csv, io, json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick, parse_mem_max

def calc_ccd(name, arch, cores_str):
    cn = int(re.sub(r'[^\d]', '', str(cores_str)) or 0)
    if cn <= 0 or re.search(r'\d{4}(g|ge|hs|hx|h|u)\b', name.lower()): return ""
    dense = any(k in (name + " " + arch).lower() for k in ["bergamo", "siena", "dense", "4c", "5c"])
    return str(max(1, (cn + (15 if dense else 7)) // (16 if dense else 8)))

def fmt_igpu(model, cores, freq):
    if not model: return ""
    extra = [p for p in [f"{cores} CUs" if cores else "", f"{freq} MHz" if (freq and "hz" not in freq.lower()) else freq] if p]
    return f"{model} ({', '.join(extra)})" if extra else model

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    try:
        raw = fetch_text(build_url(gh, "/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv"))
        for r in csv.DictReader(io.StringIO(raw)):
            name = pick(r, "name", "model", "processorname")
            if not name: continue
            cores, threads = pick(r, "ofcpucores", "numberofcores", "cores"), pick(r, "ofthreads", "numberofthreads", "threads")
            arch, max_mem, mtype, mspd, bw = pick(r, "codename", "microarchitecture", "architecture", "family"), *parse_mem_max(r)
            pv, pl = pick(r, "pciexpressversion", "pcie"), pick(r, "nativepcielanestotalusable", "pcielanes")
            ig = fmt_igpu(pick(r, "graphicsmodel", "graphics"), pick(r, "graphicscorecount", "gpucores"), pick(r, "graphicsfrequency", "gpuclock"))
            merge_item(store, norm_key(name), {"name": name, "cores": cores, "threads": threads, "ccd": calc_ccd(name, arch, cores), "baseclock": pick(r, "baseclock", "clock"), "boostclock": pick(r, "boostclock", "maxboostclock"), "l1cache": pick(r, "l1cache", "totall1cache"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": pick(r, "l3cache", "totall3cache", "cache"), "tdp": pick(r, "defaulttdp", "tdp"), "socket": pick(r, "cpusocket", "socket"), "codename": arch, "pcie": f"{pv} ({pl})" if (pv and pl) else (pv or pl), "igpu": ig, "maxmemory": max_mem, "memorytype": mtype, "memoryspeed": mspd, "bandwidth": bw}, source="GitHub")
    except Exception as e: print(f"AMD GitHub 略過: {e}")

    for page in ["List of AMD Ryzen processors", "List of AMD EPYC processors", "List of AMD Threadripper processors"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "text", "format": "json"}))
            html = json.loads(fetch_text(u, timeout=25)).get("parse", {}).get("text", {}).get("*", "")
            for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
                txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', tr)).strip()
                m_mod = re.search(r'\b((?:Ryzen|EPYC|Threadripper)\s+(?:AI\s+)?(?:\d\s+)?(?:PRO\s+)?\d{3,4}[A-Z0-9]{0,5})', txt)
                if not m_mod: continue
                mname = "AMD " + m_mod.group(1).strip()
                m_ct, m_clk, m_tdp = re.search(r'(\d{1,3})\s*\((\d{1,3})\)', txt), re.findall(r'(\d+\.\d+)\s*GHz', txt), re.search(r'(\d{2,3})\s*W\b', txt)
                m_l3, m_sock = re.search(r'(\d{1,3}\s*MB)\s*(?:L3|\b)', txt), re.search(r'\b(AM[45]|sTR[45X]|SP[356]|FP[678])\b', txt)
                m_ddr = re.search(r'(DDR\d)[-\s]*(\d{4,5})', txt, re.I)
                spd = int(m_ddr.group(2)) if m_ddr else 0
                bw = f"{(2 * spd * 8 / 1000.0):.1f}" if spd > 0 else ""
                cores = m_ct.group(1) if m_ct else ""
                ig_wp = "AMD Radeon Graphics (2 CUs, 2200 MHz)" if (re.search(r'\b[789]\d{3}(?!F\b)[A-Z0-9]*\b', mname) and "ryzen" in mname.lower()) else ""
                merge_item(store, norm_key(mname), {"name": mname, "cores": cores, "threads": m_ct.group(2) if m_ct else "", "ccd": calc_ccd(mname, "", cores), "baseclock": f"{m_clk[0]} GHz" if len(m_clk) >= 1 else "", "boostclock": f"{m_clk[1]} GHz" if len(m_clk) >= 2 else "", "l3cache": m_l3.group(1) if m_l3 else "", "socket": m_sock.group(1) if m_sock else "", "tdp": m_tdp.group(1) if m_tdp else "", "igpu": ig_wp, "memorytype": m_ddr.group(1).upper() if m_ddr else "", "memoryspeed": f"{spd} MT/s" if spd > 0 else "", "bandwidth": bw}, source="Wikipedia")
        except Exception: pass

    sock_max = {}
    for it in store.values():
        sk, spd = it.get("socket", ""), int(re.sub(r'[^\d]', '', it.get("memoryspeed", "")) or 0)
        if sk and spd > sock_max.get(sk, 0): sock_max[sk] = spd
    for it in store.values():
        sk = it.get("socket", "")
        if not it.get("bandwidth") and sk in sock_max and sock_max[sk] > 0:
            ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "sTR5", "sTRX4"]) else 2)
            it["memoryspeed"] = f"{sock_max[sk]} MT/s"
            it["bandwidth"] = f"{(ch * sock_max[sk] * 8 / 1000.0):.1f}"

    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
