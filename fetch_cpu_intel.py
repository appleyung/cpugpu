# ======== [1/2] Intel CPU 規格解析與 Wikipedia 儲存格級動態解析器 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_cap_gb, parse_mem_max, merge_item

def detect_intel_meta(name, socket):
    nl, sl = name.lower(), (socket or "").lower()
    if "xeon" in nl or any(x in sl for x in ["7529", "4710", "4677", "4189", "3647", "2066", "2011", "1366"]): return "Xeon", "伺服器及工作站"
    if "core ultra" in nl: series = "Core Ultra"
    elif "core 2" in nl: series = "Core 2"
    elif re.search(r"\bcore\s+i[3579]\b", nl): series = "Core i"
    elif "pentium" in nl: series = "Pentium"
    elif "celeron" in nl: series = "Celeron"
    else: series = "Intel CPU"
    plat = "移動平台" if re.search(r"\b\d{3,5}(hx|hk|hs|h|p|u|v|y|m|ul)\b", nl) else "個人電腦"
    return series, plat

def clean_wt(raw):
    s = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>", " ", raw, flags=re.S)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r" \1 ", s)
    s = re.sub(r"\{\{(?:hs|sort|nowrap|ubl|unbulleted list|plainlist)\|([^{}]+)\}\}", r" \1 ", s, flags=re.I)
    return re.sub(r"\{\{[^{}]+\}\}|'''|''", " ", s)

def extract_sec_arch(sec):
    m_h = re.match(r"\s*=+\s*([^=\n]+?)\s*=+", sec)
    if not m_h: return None
    h = re.sub(r"\([^)]*\)|\[[^\]]*\]|processors|microarchitecture|series|desktop|mobile|server|workstation", "", clean_wt(m_h.group(1)), flags=re.I).strip()
    return h if 3 <= len(h) <= 28 and not re.search(r"\b(list|overview|see also|references|external|notes|core i|xeon|pentium|celeron|ultra)\b", h, re.I) else None

def parse_intel_wt_row(row_raw, page_ctx, sec_arch=None):
    txt = " | ".join(clean_wt(c).strip() for c in re.split(r"\n\||\|\|", row_raw) if clean_wt(c).strip())
    m_mod = re.search(r"\b((?:Core\s+2\s+(?:Duo|Quad|Extreme)|Pentium(?:\s+Dual-Core|\s+D)?|Celeron(?:\s+D)?|Core\s+i[3579]|Core\s+Ultra\s+[3579]|Xeon(?:\s+(?:Platinum|Gold|Silver|Bronze|W|D|E|6))?)[-\s]+[A-Z0-9-]{3,12})\b", txt, re.I)
    if not m_mod: return None, None
    mname = "Intel " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
    m3, m2, m1 = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*\((\d{1,3})\)", txt), re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    cores, threads = (int(m3.group(1)) + int(m3.group(2)) + int(m3.group(3)), int(m3.group(4))) if m3 else ((int(m2.group(1)) + int(m2.group(2)), int(m2.group(3))) if m2 else ((int(m1.group(1)), int(m1.group(2))) if m1 else (None, None)))
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    m_sk = re.search(r"\b(LGA\s*\d{3,4}|FCBGA\d{4}|BGA\d{4}|Socket\s*P)\b", f"{txt} {page_ctx}", re.I)
    sk = m_sk.group(1).upper().replace("LGA", "LGA ").replace("  ", " ") if m_sk else None
    series, plat = detect_intel_meta(mname, sk)
    caches, m_tdp, m_proc = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{1,3})\s*W\b", txt), re.search(r"\b(Intel\s*\d{1,2}[A-Z]?|\d{1,2}\s*nm)\b", f"{txt} {page_ctx}", re.I)
    m_ig, m_eu, m_igc, m_cap = re.search(r"\b(Iris\s+Xe(?:\s+Graphics)?|UHD\s+Graphics(?:\s+\d{3})?|Arc\s+(?:\d{3}[VT]\s+)?Graphics)\b", f"{txt} {page_ctx}", re.I), re.search(r"\b(\d{2,3})\s*(?:EU|Xe-cores?)\b", txt, re.I), re.search(r"\b(\d{3,4})\s*MHz\b", txt, re.I), re.search(r"\b(\d{2,4}\s*GB|\d+(?:\.\d+)?\s*TB)\b", f"{txt} {page_ctx}", re.I)
    mtype, mspd = parse_mem_max(txt if re.search(r"\b(LPDDR|DDR)\d", txt, re.I) else page_ctx)
    return norm_key(mname), new_item(
        type="CPU", brand="Intel", series=series, name=mname, architecture=sec_arch, cores=cores, threads=threads,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None, l2_cache=caches[0] if len(caches) >= 2 else None, l3_cache=caches[-1] if caches else None,
        tdp=f"{m_tdp.group(1)} W" if m_tdp else None, process=m_proc.group(1) if m_proc else None, socket=sk, max_ram=parse_cap_gb(m_cap.group(1)) if m_cap else None,
        memory_type=mtype, max_memory_speed=mspd, has_igpu=bool(m_ig), igpu_model=f"Intel {m_ig.group(1)}" if m_ig else None, igpu_cores=int(m_eu.group(1)) if m_eu else None, igpu_clock=f"{m_igc.group(1)} MHz" if m_igc else None, module="1 Monolithic" if cores else None, platform=plat
    )
# ======== [1/2] 解析與 Wikipedia 上下文解析器結束 ========


# ======== [2/2] 執行 GitHub 與 Wikipedia 全世代 Intel 抓取 ========
def parse_intel_row(r):
    name = pick(r, "name", "model", "processorname")
    if not name: return None, None
    if not name.lower().startswith("intel"): name = f"Intel {name}"
    sk = pick(r, "cpusocket", "socket")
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

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=25))):
                if "intel" not in f"{r.get('brand','')} {r.get('name','')} {r.get('model','')}".lower() and not re.search(r"\b(core|xeon|pentium|celeron)\b", str(r), re.I): continue
                k, item = parse_intel_row(r)
                if k: merge_item(store, k, item, source="GitHub")
        except Exception: pass
    pages = {"List of Intel Core Ultra processors", "List of Intel Core i9 processors", "List of Intel Core i7 processors", "List of Intel Core i5 processors", "List of Intel Core i3 processors", "List of Intel Xeon processors", "List of Intel Xeon E3 microprocessors", "List of Intel Core 2 processors", "List of Intel Pentium processors", "List of Intel Celeron processors"}
    for ns, q in [("10", "Intel Core GHz"), ("10", "Intel Xeon GHz"), ("0", "\"1235U\" GHz")]:
        try:
            su = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srnamespace": ns, "srsearch": q, "srlimit": 25, "format": "json"}))
            for h in json.loads(fetch_text(su, timeout=15)).get("query", {}).get("search", []): pages.add(h["title"])
        except Exception: pass
    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for sec in re.split(r"(?=\n===+)", wt):
                ctx, s_arch = clean_wt(sec[:900]), extract_sec_arch(sec)
                for row_raw in re.split(r"\n\|-", sec):
                    k, item = parse_intel_wt_row(row_raw, ctx, s_arch)
                    if k: merge_item(store, k, item, source="Wikipedia")
        except Exception: pass
    with open("cache_cpu_intel.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_intel.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
