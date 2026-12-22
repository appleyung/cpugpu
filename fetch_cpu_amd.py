# ======== [1/2] AMD CPU 系列、平台與 CCD 模組判斷 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_mem_max, merge_item

def detect_meta(name, arch, socket, cores):
    nl, sl = name.lower(), (socket or "").lower()
    if "epyc" in nl: series = "EPYC"
    elif "threadripper" in nl: series = "Threadripper"
    elif "ryzen" in nl: series = "Ryzen"
    elif "athlon" in nl: series = "Athlon"
    elif "fx-" in nl: series = "FX-Series"
    elif re.search(r"\ba(?:4|6|8|10|12)-\d{4}", nl): series = "A-Series"
    else: series = "AMD CPU"
    if any(k in nl for k in ["epyc", "threadripper"]) or any(x in sl for x in ["sp3", "sp5", "sp6", "str4", "str5", "strx4", "swrx8"]):
        plat = "伺服器及工作站"
    elif re.search(r"\b\d{4}(hx|hs|h|u|m|z1|z2)\b", nl) or any(x in sl for x in ["fp6", "fp7", "fp8", "fl1"]):
        plat = "移動平台"
    else:
        plat = "個人電腦"
    if not cores: mod = None
    elif plat == "移動平台" or re.search(r"\b\d{4}ge?\b", nl): mod = "1 Monolithic"
    else:
        step = 16 if any(k in f"{nl} {(arch or '').lower()}" for k in ["bergamo", "siena", "dense", "4c", "5c"]) else 8
        mod = f"{max(1, (cores + step - 1) // step)} CCD"
    return series, plat, mod
# ======== [1/2] 判斷邏輯結束 ========



def parse_amd_row(r):
    name = pick(r, "name", "model", "processorname")
    if not name: return None, None
    cores, threads = parse_int(pick(r, "ofcpucores", "numberofcores", "cores")), parse_int(pick(r, "ofthreads", "numberofthreads", "threads"))
    arch, code, sk = pick(r, "microarchitecture", "architecture", "zen"), pick(r, "codename", "family"), pick(r, "cpusocket", "socket")
    series, plat, mod = detect_meta(name, f"{arch} {code}", sk, cores)
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'supportedmemory')} {pick(r, 'memoryspeed', 'maxmemoryspeed')}")
    pv, pl = pick(r, "pciexpressversion", "pcie"), pick(r, "nativepcielanestotalusable", "pcielanes")
    raw_ig = re.sub(r"\(.*?\)", "", pick(r, "graphicsmodel", "graphics") or "").strip()
    ig_m = None if (not raw_ig or any(x in raw_ig.lower() for x in ["discrete", "required", "none", "no graphics"])) else raw_ig
    ig_f = pick(r, "graphicsfrequency", "gpuclock")
    if ig_f and "hz" not in ig_f.lower(): ig_f = f"{ig_f} MHz"
    return norm_key(name), new_item(
        type="CPU", brand="AMD", series=series, name=name, architecture=arch, codename=code,
        cores=cores, threads=threads, boost_clock=pick(r, "boostclock", "maxboostclock"),
        base_clock=pick(r, "baseclock", "clock"), l1_cache=pick(r, "l1cache", "totall1cache"),
        l2_cache=pick(r, "l2cache", "totall2cache"), l3_cache=pick(r, "l3cache", "totall3cache", "cache"),
        tdp=pick(r, "defaulttdp", "tdp"), process=pick(r, "process", "manufacturingprocess", "lithography"),
        socket=sk, tjmax=pick(r, "maxoperatingtemperaturetjmax", "tjmax", "maxtemp"),
        pcie=f"{pv} ({pl})" if (pv and pl) else (pv or pl), memory_type=mtype, max_memory_speed=mspd,
        has_igpu=bool(ig_m), igpu_model=ig_m, igpu_cores=parse_int(pick(r, "graphicscorecount", "gpucores")),
        igpu_clock=ig_f, module=mod, platform=plat
    )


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
        spd_n = parse_int(it.get("max_memory_speed")) or 0
        if sk and spd_n > 0:
            cur = sock_info.setdefault(sk, {"spd": 0, "mtype": it.get("memory_type")})
            if spd_n > cur["spd"]: cur["spd"] = spd_n
    for it in store.values():
        sk = (it.get("socket") or "").upper()
        if sk in sock_info and sock_info[sk]["spd"] > 0:
            if not it.get("max_memory_speed"): it["max_memory_speed"] = f"{sock_info[sk]['spd']} MT/s"
            if not it.get("memory_type"): it["memory_type"] = sock_info[sk]["mtype"]

    sock_mem = {}
    for it in store.values():
        sk = (it.get("socket") or "").upper()
        spd = parse_int(it.get("max_memory_speed")) or 0
        if sk and spd > 0:
            cur = sock_mem.setdefault(sk, {"spd": 0, "mtype": it.get("memory_type")})
            if spd > cur["spd"]:
                cur.update({"spd": spd, "mtype": it.get("memory_type") or cur["mtype"]})
    for it in store.values():
        sk = (it.get("socket") or "").upper()
        if sk in sock_mem and sock_mem[sk]["spd"] > 0:
            if not it.get("max_memory_speed"): it["max_memory_speed"] = f"{sock_mem[sk]['spd']} MT/s"
            if not it.get("memory_type"): it["memory_type"] = sock_mem[sk]["mtype"]


    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 33 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()