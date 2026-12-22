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

# ======== [2/2] AMD CSV 與 Wikipedia 動態抓取 (寫入獨立 max_ram 欄位) ========
def parse_amd_row(r):
    name = pick(r, "name", "model", "processorname")
    if not name: return None, None
    if not name.lower().startswith("amd"): name = f"AMD {name}"
    cores, threads = parse_int(pick(r, "ofcpucores", "numberofcores", "cores")), parse_int(pick(r, "ofthreads", "numberofthreads", "threads"))
    sk = pick(r, "cpusocket", "socket")
    series, plat, mod = detect_meta(name, pick(r, "architecture"), sk, cores)
    mtype, mspd = parse_mem_max(f"{pick(r, 'systemmemorytype', 'memorytype')} {pick(r, 'systemmemoryspecification', 'memoryspeed')}")
    max_ram = parse_cap_gb(pick(r, "maxmemory", "maxmemorysize", "memorysize"))
    ig_m = pick(r, "graphicsmodel", "graphics")
    if ig_m and any(x in ig_m.lower() for x in ["discrete", "required", "none", "no graphics"]): ig_m = None
    return norm_key(name), new_item(
        type="CPU", brand="AMD", series=series, name=name, architecture=pick(r, "architecture"),
        codename=pick(r, "codename", "family"), cores=cores, threads=threads or cores,
        boost_clock=pick(r, "maxboostclock", "boostclock"), base_clock=pick(r, "baseclock", "clock"),
        l1_cache=pick(r, "l1cache", "totall1cache"), l2_cache=pick(r, "l2cache", "totall2cache"),
        l3_cache=pick(r, "l3cache", "totall3cache"), tdp=pick(r, "defaulttdp", "tdp"),
        process=pick(r, "processortechnologyforcpucores", "process"), socket=sk, tjmax=pick(r, "maxoperatingtemperaturetjmax", "tjmax"),
        pcie=pick(r, "pciexpressversion", "pcie"), max_ram=max_ram, memory_type=mtype, max_memory_speed=mspd,
        has_igpu=bool(ig_m), igpu_model=ig_m, igpu_cores=parse_int(pick(r, "graphicscorecount")),
        igpu_clock=pick(r, "graphicsfrequency"), module=mod, platform=plat
    )

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=25))):
                if "amd" not in f"{r.get('brand','')} {r.get('name','')} {r.get('model','')}".lower() and not re.search(r"\b(ryzen|epyc|threadripper|athlon|fx-)\b", str(r), re.I): continue
                k, item = parse_amd_row(r)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass
    for page in ["List of AMD Ryzen processors", "List of AMD EPYC processors", "List of AMD Threadripper processors"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b((?:Ryzen\s+(?:AI\s+)?[3579]|EPYC|Threadripper(?:\s+PRO)?)\s+[A-Z0-9-]{4,12})\b", txt, re.I)
                if not m_mod: continue
                mname = "AMD " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                m_cap = re.search(r"\b(\d{2,4}\s*GB|\d+(?:\.\d+)?\s*TB)\b", txt, re.I)
                mtype, mspd = parse_mem_max(txt)
                merge_item(store, norm_key(mname), new_item(type="CPU", brand="AMD", name=mname, max_ram=parse_cap_gb(m_cap.group(1)) if m_cap else None, memory_type=mtype, max_memory_speed=mspd), source="Wikipedia")
        except Exception: pass
    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
