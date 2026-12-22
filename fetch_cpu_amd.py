import csv, io, json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick, parse_mem_max

def calc_module(name, arch, cores_str):
    cn = int(re.sub(r"[^\d]", "", str(cores_str)) or 0)
    if cn <= 0 or re.search(r"\d{4}(g|ge|hs|hx|h|u|z\d)\b", name.lower()): return "1 Monolithic" if cn > 0 else ""
    dense = any(k in (name + " " + arch).lower() for k in ["bergamo", "siena", "dense", "4c", "5c"])
    ccds = max(1, (cn + (15 if dense else 7)) // (16 if dense else 8))
    return f"{ccds} CCD"

def detect_series_plat(name, socket):
    nl, sl = name.lower(), socket.lower()
    series = "EPYC" if "epyc" in nl else ("Threadripper" if "threadripper" in nl else ("Ryzen" if "ryzen" in nl else ("Athlon" if "athlon" in nl else "AMD CPU")))
    if "epyc" in nl or any(x in sl for x in ["sp3", "sp5", "sp6"]): plat = "伺服器"
    elif re.search(r"\b\d{4}(hx|hs|h|u|m|z1)\b", nl) or any(x in sl for x in ["fp6", "fp7", "fp8", "fl1"]): plat = "移動平台"
    else: plat = "個人電腦"
    return series, plat

def parse_amd_row(r):
    name = pick(r, "name", "model", "processorname")
    if not name: return None, {}
    cores = re.sub(r"[^\d]", "", pick(r, "ofcpucores", "numberofcores", "cores"))
    threads = re.sub(r"[^\d]", "", pick(r, "ofthreads", "numberofthreads", "threads"))
    arch = pick(r, "microarchitecture", "architecture", "zen")
    code = pick(r, "codename", "family")
    sk = pick(r, "cpusocket", "socket")
    series, plat = detect_series_plat(name, sk)
    _, mtype, mspd, bw = parse_mem_max(r)
    pv, pl = pick(r, "pciexpressversion", "pcie"), pick(r, "nativepcielanestotalusable", "pcielanes")
    ig_m = re.sub(r"\(.*?\)", "", pick(r, "graphicsmodel", "graphics")).strip()
    ig_c = re.sub(r"[^\d]", "", pick(r, "graphicscorecount", "gpucores"))
    ig_f = pick(r, "graphicsfrequency", "gpuclock")
    if ig_f and "hz" not in ig_f.lower(): ig_f = f"{ig_f} MHz"
    return norm_key(name), {
        "type": "CPU", "brand": "AMD", "series": series, "name": name,
        "architecture": arch, "codename": code, "cores": cores, "threads": threads,
        "boost_clock": pick(r, "boostclock", "maxboostclock"), "base_clock": pick(r, "baseclock", "clock"),
        "l1_cache": pick(r, "l1cache", "totall1cache"), "l2_cache": pick(r, "l2cache", "totall2cache"),
        "l3_cache": pick(r, "l3cache", "totall3cache", "cache"), "tdp": pick(r, "defaulttdp", "tdp"),
        "process": pick(r, "process", "manufacturingprocess", "lithography"), "socket": sk,
        "tjmax": pick(r, "maxoperatingtemperaturetjmax", "tjmax", "maxtemp"),
        "pcie": f"{pv} ({pl})" if (pv and pl) else (pv or pl),
        "memory_type": mtype, "max_memory_speed": mspd, "has_igpu": bool(ig_m),
        "igpu_model": ig_m, "igpu_cores": ig_c, "igpu_clock": ig_f,
        "module": calc_module(name, f"{arch} {code}", cores), "platform": plat, "_bw": bw
    }
def run():
    store, sock_info = {}, {}
    gh, wp = ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    try:
        raw = fetch_text(build_url(gh, "/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv"))
        for r in csv.DictReader(io.StringIO(raw)):
            k, item = parse_amd_row(r)
            if k: merge_item(store, k, item, source="GitHub")
    except Exception as e: print(f"AMD GitHub 略過: {e}")

    for page in ["List of AMD Ryzen processors", "Ryzen", "List of AMD EPYC processors", "List of AMD Threadripper processors"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "text", "format": "json"}))
            plain = re.sub(r"<[^>]+>", " ", json.loads(fetch_text(u, timeout=25)).get("parse", {}).get("text", {}).get("*", ""))
            for sk, mt, sp in re.findall(r"\b(AM[45]|sTR[45X]|SP[356]|FP[678])\b[^.]{0,160}?\b(LPDDR\dX?|DDR\d)[-\s]*(\d{4,5})", plain, re.I):
                cur = sock_info.setdefault(sk.upper(), {"spd": 0, "mtype": mt.upper()})
                if int(sp) > cur["spd"]: cur.update({"spd": int(sp), "mtype": mt.upper()})
        except Exception: pass

    for it in store.values():
        sk = (it.get("socket") or "").upper()
        spd_n = int(re.sub(r"[^\d]", "", it.get("max_memory_speed", "")) or 0)
        if sk and spd_n > 0:
            cur = sock_info.setdefault(sk, {"spd": 0, "mtype": it.get("memory_type", "")})
            if spd_n > cur["spd"]: cur["spd"] = spd_n
    for it in store.values():
        sk = (it.get("socket") or "").upper()
        if sk in sock_info and sock_info[sk]["spd"] > 0:
            if not it.get("max_memory_speed"): it["max_memory_speed"] = f"{sock_info[sk]['spd']} MT/s"
            if not it.get("memory_type"): it["memory_type"] = sock_info[sk]["mtype"]
        it.pop("_bw", None)

    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 27 欄原子化雙源合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
