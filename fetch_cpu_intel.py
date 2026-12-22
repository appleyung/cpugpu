# ======== [1/2] Intel CPU 規格解析與插槽/獨立 max_ram 欄位判斷 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_cap_gb, parse_mem_max, merge_item

def infer_intel_socket(nl):
    if any(k in nl for k in ["core 2", "pentium d", "pentium dual-core", "celeron d"]) or re.search(r"\b(?:core\s*2|pentium|celeron)\s+(?:qx|q|e|x)\d{4}\b", nl): return "LGA 775"
    if re.search(r"\bi[3579]-1[234]\d{3}", nl): return "LGA 1700"
    if re.search(r"\bcore\s+ultra\s+[579]\s+2\d{2}", nl): return "LGA 1851"
    if re.search(r"\bi[3579]-1[01]\d{3}", nl): return "LGA 1200"
    if re.search(r"\bi[3579]-[6789]\d{3}", nl): return "LGA 1151"
    return None

def detect_intel_meta(name, socket):
    nl, sl = name.lower(), (socket or "").lower()
    if "xeon" in nl or any(x in sl for x in ["4677", "4189", "3647", "2066", "2011", "1366"]): return "Xeon", "伺服器及工作站"
    if "core ultra" in nl: series = "Core Ultra"
    elif "core 2" in nl: series = "Core 2"
    elif re.search(r"\bcore\s+i[3579]\b", nl): series = "Core i"
    elif "pentium" in nl: series = "Pentium"
    elif "celeron" in nl: series = "Celeron"
    else: series = "Intel CPU"
    plat = "移動平台" if re.search(r"\b\d{4,5}(hx|hk|hs|h|p|u|v|y|m)\b", nl) else "個人電腦"
    return series, plat

def parse_intel_row(r):
    name = pick(r, "name", "model", "processorname")
    if not name: return None, None
    if not name.lower().startswith("intel"): name = f"Intel {name}"
    sk = pick(r, "cpusocket", "socket") or infer_intel_socket(name.lower())
    series, plat = detect_intel_meta(name, sk)
    cores, threads = parse_int(pick(r, "ofcpucores", "numberofcores", "cores")), parse_int(pick(r, "ofthreads", "numberofthreads", "threads"))
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'supportedmemory')} {pick(r, 'memoryspeed', 'maxmemoryspeed')}")
    max_ram = parse_cap_gb(pick(r, "maxmemory", "maxmemorysize", "memorysize"))
    ig_m = pick(r, "graphicsmodel", "graphics")
    if ig_m and any(x in ig_m.lower() for x in ["none", "no graphics", "discrete"]): ig_m = None
    return norm_key(name), new_item(
        type="CPU", brand="Intel", series=series, name=name, architecture=pick(r, "microarchitecture", "architecture"),
        codename=pick(r, "codename", "family"), cores=cores, threads=threads or cores,
        boost_clock=pick(r, "boostclock", "maxturbofrequency"), base_clock=pick(r, "baseclock", "clock"),
        l2_cache=pick(r, "l2cache", "totall2cache"), l3_cache=pick(r, "l3cache", "totall3cache", "cache"),
        tdp=pick(r, "defaulttdp", "tdp"), process=pick(r, "process", "lithography"), socket=sk,
        max_ram=max_ram, memory_type=mtype, max_memory_speed=mspd, has_igpu=bool(ig_m), igpu_model=ig_m,
        module="1 Monolithic" if cores else None, platform=plat
    )
# ======== [1/2] 解析與最大記憶體判斷結束 ========



# ======== [2/2] 執行 GitHub 與 Wikipedia 全世代 Intel 抓取 ========
def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=25))):
                if "intel" not in f"{r.get('brand','')} {r.get('name','')} {r.get('model','')}".lower() and not re.search(r"\b(core|xeon|pentium|celeron)\b", str(r), re.I): continue
                k, item = parse_intel_row(r)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass

    pages = ["List of Intel Core 2 processors", "List of Intel Pentium processors", "List of Intel Core i7 processors", "List of Intel Core i5 processors", "List of Intel Core i9 processors", "List of Intel Core Ultra processors"]
    for page in pages:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r"\n\|-", wt):
                txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r"\b((?:Core\s+2\s+(?:Duo|Quad|Extreme)|Pentium(?:\s+Dual-Core|\s+D)?|Core\s+i[3579]|Core\s+Ultra\s+[579])\s+[A-Z0-9-]{3,12})\b", txt, re.I)
                if not m_mod: continue
                mname = "Intel " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
                sk = "LGA 775" if ("775" in txt or infer_intel_socket(mname.lower()) == "LGA 775") else infer_intel_socket(mname.lower())
                series, plat = detect_intel_meta(mname, sk)
                m_clk, m_tdp = re.search(r"(\d+\.\d+)\s*GHz", txt, re.I), re.search(r"(\d{2,3})\s*W\b", txt)
                item = new_item(
                    type="CPU", brand="Intel", series=series, name=mname, socket=sk,
                    base_clock=f"{m_clk.group(1)} GHz" if m_clk else None,
                    tdp=f"{m_tdp.group(1)} W" if m_tdp else None, platform=plat
                )
                merge_item(store, norm_key(mname), item, source="Wikipedia")
        except Exception: pass

    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f:
        json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json 35 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
