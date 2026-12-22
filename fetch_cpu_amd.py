# ======== [1/2] AMD CPU 系列、平台、CCD 與零寫死動態架構解析 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_cap_gb, parse_mem_max, merge_item

def detect_meta(name, arch, socket, cores):
    nl, sl = name.lower(), (socket or "").lower()
    if "epyc" in nl: series = "EPYC"
    elif "threadripper" in nl: series = "Threadripper"
    elif "ryzen" in nl: series = "Ryzen"
    elif "athlon" in nl: series = "Athlon"
    elif "fx-" in nl: series = "FX-Series"
    elif re.search(r"\ba(?:4|6|8|10|12)-\d{4}", nl): series = "A-Series"
    else: series = "AMD CPU"
    if any(k in nl for k in ["epyc", "threadripper"]) or any(x in sl for x in ["sp3", "sp5", "sp6", "str4", "str5", "strx4", "swrx8"]): plat = "伺服器及工作站"
    elif re.search(r"\b\d{4}(hx|hs|h|u|m|z1|z2)\b", nl) or any(x in sl for x in ["fp6", "fp7", "fp8", "fl1"]): plat = "移動平台"
    else: plat = "個人電腦"
    if not cores: mod = None
    elif plat == "移動平台" or re.search(r"\b\d{4}ge?\b", nl): mod = "1 Monolithic"
    else:
        step = 16 if any(k in f"{nl} {(arch or '').lower()}" for k in ["bergamo", "siena", "dense", "4c", "5c"]) else 8
        mod = f"{max(1, (cores + step - 1) // step)} CCD"
    return series, plat, mod

def extract_amd_sec_arch(sec):
    m_h = re.match(r"\s*=+\s*([^=\n]+?)\s*=+", sec)
    if not m_h: return None
    h = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}|\([^)]*\)|processors|series|desktop|mobile|server|workstation", "", m_h.group(1), flags=re.I).strip()
    return h if 3 <= len(h) <= 28 and not re.search(r"\b(list|overview|see also|references|external|notes|ryzen|epyc|threadripper|athlon)\b", h, re.I) else None

def parse_amd_wt_row(row_raw, page_ctx, sec_arch=None):
    txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
    m_mod = re.search(r"\b((?:Ryzen\s+(?:AI\s+)?[3579]|EPYC|Threadripper(?:\s+PRO)?|A(?:4|6|8|10|12)|FX|Athlon(?:\s+II)?)\s*-?[A-Z0-9-]{3,12})\b", txt, re.I)
    if not m_mod: return None, None
    mname = "AMD " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
    m_ct = re.search(r"\b(\d{1,3})\s*\((\d{1,3})\)", txt)
    cores, threads = (int(m_ct.group(1)), int(m_ct.group(2))) if m_ct else (None, None)
    clks = sorted([float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*GHz\b", txt, re.I) if 0.8 <= float(x) <= 6.5])
    m_sk = re.search(r"\b(AM[2345]\+?|FM[12]\+?|FS1r2|FP[45678]|SP[356]|sTR[45X]|sWRX8)\b", f"{txt} {page_ctx}", re.I)
    m_tdp, m_proc = re.search(r"\b(\d{2,3})\s*W\b", txt), re.search(r"\b(\d{1,2}\s*nm)\b", f"{txt} {page_ctx}", re.I)
    caches, m_cap = re.findall(r"\b(\d+(?:\.\d+)?\s*(?:KB|MB))\b", txt, re.I), re.search(r"\b(\d{2,4}\s*GB|\d+(?:\.\d+)?\s*TB)\b", f"{txt} {page_ctx}", re.I)
    m_ig, m_cu, m_igc = re.search(r"\b(Radeon\s+(?:\d{3,4}[MS]|Vega\s*\d{1,2}|R\d|Graphics))\b", f"{txt} {page_ctx}", re.I), re.search(r"\b(\d{1,2})\s*CUs?\b", txt, re.I), re.search(r"\b(\d{3,4})\s*MHz\b", txt, re.I)
    mtype, mspd = parse_mem_max(f"{txt} {page_ctx}")
    sk = m_sk.group(1) if m_sk else None
    series, plat, mod = detect_meta(mname, sec_arch, sk, cores)
    return norm_key(mname), new_item(
        type="CPU", brand="AMD", series=series, name=mname, architecture=sec_arch, cores=cores, threads=threads,
        base_clock=f"{clks[0]} GHz" if clks else None, boost_clock=f"{clks[-1]} GHz" if len(clks) > 1 else None,
        l2_cache=caches[0] if len(caches) >= 2 else None, l3_cache=caches[-1] if caches else None, tdp=f"{m_tdp.group(1)} W" if m_tdp else None,
        process=m_proc.group(1) if m_proc else None, socket=sk, max_ram=parse_cap_gb(m_cap.group(1)) if m_cap else None,
        memory_type=mtype, max_memory_speed=mspd, has_igpu=bool(m_ig), igpu_model=f"AMD {m_ig.group(1)}" if m_ig else None,
        igpu_cores=int(m_cu.group(1)) if m_cu else None, igpu_clock=f"{m_igc.group(1)} MHz" if m_igc else None, module=mod, platform=plat
    )
# ======== [1/2] 判斷與 Wikipedia 解析邏輯結束 ========

# ======== [2/2] AMD CSV 與 Wikipedia 動態抓取 (含全系列動態章節架構) ========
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
    pages = ["List of AMD Ryzen processors", "List of AMD EPYC processors", "Template:AMD EPYC 9000 Series", "Template:AMD EPYC Dense 9000 Series", "List of AMD Threadripper processors", "List of AMD Accelerated Processing Unit processors", "List of AMD FX processors", "List of AMD Athlon processors"]
    for page in pages:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for sec in re.split(r"(?=\n===+)", wt):
                ctx, s_arch = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", sec[:800]), extract_amd_sec_arch(sec)
                for row_raw in re.split(r"\n\|-", sec):
                    k, item = parse_amd_wt_row(row_raw, ctx, s_arch)
                    if k: merge_item(store, k, item, source="Wikipedia")
        except Exception: pass
    with open("cache_cpu_amd.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_cpu_amd.json 38 欄原子化合成完成: {len(store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
