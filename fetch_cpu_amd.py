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
    store, sock_info, gh, wp = {}, {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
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

    for page in ["List of AMD Ryzen processors", "Ryzen", "List of AMD EPYC processors", "List of AMD Threadripper processors"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "text", "format": "json"}))
            plain = re.sub(r'<[^>]+>', ' ', json.loads(fetch_text(u, timeout=25)).get("parse", {}).get("text", {}).get("*", ""))
            for sk, sp in re.findall(r'\b(AM[45]|sTR[45X]|SP[356]|FP[678])\b[^.]{0,160}?\bDDR\d[-\s]*(\d{4,5})', plain, re.I):
                cur = sock_info.setdefault(sk, {"spd": 0, "cap": 0})
                if int(sp) > cur["spd"]: cur["spd"] = int(sp)
            for sk, cp in re.findall(r'\b(AM[45]|sTR[45X]|SP[356]|FP[678])\b[^.]{0,200}?\bMaximum memory:\s*(\d{2,4})\s*GB', plain, re.I):
                cur = sock_info.setdefault(sk, {"spd": 0, "cap": 0})
                if int(cp) > cur["cap"]: cur["cap"] = int(cp)
        except Exception: pass

    for it in store.values():
        sk, spd_n = it.get("socket", ""), int(re.sub(r'[^\d]', '', it.get("memoryspeed", "")) or 0)
        if sk and spd_n > 0:
            cur = sock_info.setdefault(sk, {"spd": 0, "cap": 0})
            if spd_n > cur["spd"]: cur["spd"] = spd_n
    for it in store.values():
        sk = it.get("socket", "")
        if sk in sock_info:
            if not it.get("maxmemory") and sock_info[sk]["cap"] > 0: it["maxmemory"] = f"{sock_info[sk]['cap']} GB"
            if not it.get("bandwidth") and sock_info[sk]["spd"] > 0:
                ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "sTR5", "sTRX4"]) else 2)
                it["memoryspeed"], it["bandwidth"] = f"{sock_info[sk]['spd']} MT/s", f"{(ch * sock_info[sk]['spd'] * 8 / 1000.0):.1f}"

    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
