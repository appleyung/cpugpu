# ======== [1/2] Apple Silicon 38 欄動態 CSV 與 Wikipedia 解析器 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_cap_gb, parse_mem_max, merge_item

def build_apple_cpu(name, cores=None, gpu_cores=None, bw=None, mem_txt=None, proc=None, clk=None):
    nl = name.lower()
    m_gen = re.search(r"\bm(\d)\b", nl)
    gen = m_gen.group(1) if m_gen else "1"
    plat = "伺服器及工作站" if "ultra" in nl else "移動平台"
    mtype, mspd = parse_mem_max(mem_txt or "Unified Memory")
    caps = [parse_cap_gb(x) for x in re.findall(r"\b(\d{2,3}\s*GB)\b", mem_txt or "", re.I)]
    return new_item(
        type="CPU", brand="Apple", series=f"M{gen} Series", name=name, architecture=f"Apple M{gen}", isa="ARM64",
        cores=cores, threads=cores, boost_clock=clk, process=proc, max_ram=max([c for c in caps if c], default=None),
        memory_type=mtype or "Unified Memory", max_memory_speed=mspd, bandwidth=f"{bw} GB/s" if bw else None,
        has_igpu=True, igpu_model=f"{name} GPU", igpu_cores=gpu_cores,
        module="UltraFusion" if "ultra" in nl else "1 Monolithic", platform=plat
    )

def parse_apple_csv_row(r):
    if "apple" not in f"{r.get('brand','')} {r.get('name','')} {r.get('model','')}".lower(): return None, None
    nm = pick(r, "name", "model")
    if not nm or not re.search(r"\bm\d\b", nm, re.I): return None, None
    if not nm.lower().startswith("apple"): nm = f"Apple {nm}"
    it = build_apple_cpu(
        nm, cores=parse_int(pick(r, "cores")), gpu_cores=parse_int(pick(r, "gpucores")),
        bw=pick(r, "bandwidth"), mem_txt=f"{pick(r, 'maxmemory')} {pick(r, 'memorytype')} {pick(r, 'memoryspeed')}",
        proc=pick(r, "process"), clk=pick(r, "boostclock", "baseclock")
    )
    return norm_key(nm), it

def parse_apple_wt_dynamic(wt, store):
    for row_raw in re.split(r"\n\|-", wt):
        txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
        m_mod = re.search(r"\b(M\d(?:\s+(?:Pro|Max|Ultra))?)\b", txt)
        if not m_mod: continue
        nm = f"Apple {re.sub(r'\s+', ' ', m_mod.group(1)).strip()}"
        m_c = re.search(r"\b(\d{1,2})[-\s]*core\s*CPU\b", txt, re.I)
        m_g = re.search(r"\b(\d{1,2})[-\s]*core\s*GPU\b", txt, re.I)
        m_bw = re.search(r"(\d{2,3}(?:\.\d+)?)\s*GB/s", txt, re.I)
        m_clk = re.search(r"(\d+\.\d+)\s*GHz", txt, re.I)
        m_proc = re.search(r"\b([2345]\s*nm)\b", txt, re.I)
        it = build_apple_cpu(nm, int(m_c.group(1)) if m_c else None, int(m_g.group(1)) if m_g else None, m_bw.group(1) if m_bw else None, txt, m_proc.group(1) if m_proc else None, f"{m_clk.group(1)} GHz" if m_clk else None)
        merge_item(store, norm_key(nm), it, source="Wikipedia")
# ======== [1/2] Apple 解析器結束 ========
# ======== [2/2] 執行 Apple 多來源抓取與快取匯出 ========
def run():
    cpu_store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/apple-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv", "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                k, item = parse_apple_csv_row(r)
                if k: merge_item(cpu_store, k, item, source="GitHub")
        except Exception: pass

    pages = {"List of Apple silicon processors"}
    try:
        s_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": "\"Apple silicon\" processor cores", "srlimit": 12, "format": "json"}))
        for hit in json.loads(fetch_text(s_url, timeout=15)).get("query", {}).get("search", []): pages.add(hit["title"])
    except Exception: pass

    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_apple_wt_dynamic(wt, cpu_store)
        except Exception: pass

    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            for r in (data if isinstance(data, list) else (data.get("results") or list(data.values()))):
                if not isinstance(r, dict): continue
                hw, model, tps = pick(r, "gpu", "cpu", "device", "hardware", "name"), (pick(r, "model", "modelname") or "").lower(), pick(r, "tg", "gen", "tokenspersec", "tps", "speed")
                if not hw or not tps or "apple" not in hw.lower(): continue
                slot = "ai_q4_14b" if ("12b" in model or "14b" in model) else ("ai_q4_8b" if ("9b" in model or "8b" in model) else ("ai_q4_32b" if ("26b" in model or "27b" in model) else ("ai_q4_70b" if ("70b" in model or "35b" in model or "32b" in model) else "")))
                if slot:
                    val = f"{float(re.search(r'\d+(?:\.\d+)?', str(tps)).group(0)):.1f} t/s (實測)"
                    merge_item(cpu_store, norm_key(hw), new_item(type="CPU", brand="Apple", name=hw, **{slot: val}), source="GitHub")
        except Exception: pass

    with open("cache_apple.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": list(cpu_store.values()), "gpu": []}, f, ensure_ascii=False, indent=2)
    print(f"cache_apple.json 38 欄全線上動態合成完成: CPU {len(cpu_store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
