# ======== [1/2] Apple CSV 與 Wikipedia OEM 核心變體解析 ========
import csv, io, json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_mem_max, merge_item

def parse_apple_csv_row(r):
    name = pick(r, "name", "model", "processorname", "cpuname")
    brand = (pick(r, "brand", "vendor", "manufacturer") or "").lower()
    if not name or ("apple" not in name.lower() and "apple" not in brand): return None, None
    if not name.lower().startswith("apple"): name = f"Apple {name}"
    mtype, mspd = parse_mem_max(f"{pick(r, 'memorytype', 'memory')} {pick(r, 'memoryspeed', 'maxmemoryspeed')}")
    cores, g_cores = parse_int(pick(r, "cores", "totalcores")), parse_int(pick(r, "gpucores", "graphicscorecount"))
    mod = "2 Die UltraFusion" if any(k in name.lower() for k in ["ultra", "extreme"]) else "1 Monolithic"
    return norm_key(name), new_item(
        type="CPU", brand="Apple", series="Apple Silicon", name=name, architecture=pick(r, "architecture"),
        cores=cores, threads=parse_int(pick(r, "threads")) or cores, boost_clock=pick(r, "boostclock"),
        base_clock=pick(r, "baseclock"), l2_cache=pick(r, "l2cache"), l3_cache=pick(r, "l3cache"),
        tdp=pick(r, "tdp"), process=pick(r, "process", "lithography"), vram=parse_int(pick(r, "maxmemory")),
        memory_type=mtype or "Unified Memory", max_memory_speed=mspd, has_igpu=True,
        igpu_model=f"Apple {g_cores}-Core GPU" if g_cores else "Apple Integrated GPU", igpu_cores=g_cores, module=mod, platform="移動平台"
    )

def parse_apple_wt_dynamic(wt, store):
    for row_raw in re.split(r"\n\|-", wt):
        cells = [re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", c).strip() for c in re.split(r"\n\||\|\|", row_raw) if c.strip()]
        if len(cells) < 3: continue
        txt = " | ".join(cells)
        if not re.search(r"(\d+\s*core|\d+\.\d+\s*GHz|\d+\s*GB/s)", txt, re.I): continue
        raw_name = re.sub(r"^[!|]+", "", cells[0]).split("(")[0].strip()
        if not raw_name or len(raw_name) > 28 or any(w in raw_name.lower() for w in ["model", "chip", "processor", "cores", "gpu", "memory", "release"]): continue
        base = raw_name if raw_name.lower().startswith("apple") else f"Apple {raw_name}"
        c_list = [int(x) for x in re.findall(r"\b(\d{1,2})[-\s]*core\s*CPU", txt, re.I)]
        g_list = [int(x) for x in re.findall(r"\b(\d{1,3})[-\s]*core\s*GPU", txt, re.I)]
        m_bw, m_clk = re.search(r"(\d{2,4}(?:\.\d+)?)\s*GB/s", txt, re.I), re.search(r"(\d+\.\d+)\s*GHz", txt, re.I)
        caps = [int(x) for x in re.findall(r"\b(\d{2,4})\s*GB\b", txt, re.I) if int(x) >= 8]
        pairs = list(zip(c_list, g_list)) if (len(c_list) == len(g_list) and len(c_list) > 1) else [(c_list[0] if c_list else None, g_list[0] if g_list else None)]
        for cc, gc in pairs:
            mname = f"{base} ({cc}-Core CPU / {gc}-Core GPU)" if (len(pairs) > 1 and cc and gc) else base
            it = new_item(
                type="CPU", brand="Apple", series="Apple Silicon", name=mname, cores=cc, threads=cc,
                boost_clock=f"{m_clk.group(1)} GHz" if m_clk else None, vram=max(caps) if caps else None,
                memory_type="Unified Memory", has_igpu=True, igpu_cores=gc,
                igpu_model=f"Apple {gc}-Core GPU" if gc else "Apple Integrated GPU", platform="移動平台"
            )
            if m_bw: it["_bw"] = float(m_bw.group(1))
            merge_item(store, norm_key(mname), it, source="Wikipedia")
# ======== [1/2] Apple 解析區塊結束 ========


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
    print(f"cache_apple.json 35 欄全線上動態合成完成: CPU {len(cpu_store)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========


