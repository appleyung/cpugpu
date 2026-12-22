import json, re, urllib.parse
from spec_utils import new_item, norm_key, fetch_text, build_url, pick, parse_int, merge_item

def parse_apple_wt(wt, store):
    for row_raw in re.split(r"\n\|-", wt):
        txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
        m_mod = re.search(r"\b(M[1-5](?:\s+(?:Pro|Max|Ultra))?)\b", txt)
        if not m_mod: continue
        mname = "Apple " + re.sub(r"\s+", " ", m_mod.group(1)).strip()
        gen = m_mod.group(1)[:2].upper()
        m_cpu = re.search(r"\b(\d{1,2})[-\s]*core\s*CPU", txt, re.I)
        m_gpu = re.search(r"\b(\d{1,2})[-\s]*core\s*GPU", txt, re.I)
        m_bw = re.search(r"(\d{2,4}(?:\.\d+)?)\s*GB/s", txt, re.I)
        m_clk = re.search(r"(\d+\.\d+)\s*GHz", txt, re.I)
        caps = [int(x) for x in re.findall(r"\b(\d{2,3})\s*GB\b", txt, re.I) if int(x) >= 8]
        g_cores = int(m_gpu.group(1)) if m_gpu else None
        mod = "2 Die UltraFusion" if "ultra" in mname.lower() else "1 Monolithic"
        item = new_item(
            type="CPU", brand="Apple", series="M-Series", name=mname,
            architecture=f"Apple {gen} ARM64", codename=f"{gen} Silicon",
            cores=int(m_cpu.group(1)) if m_cpu else None, threads=int(m_cpu.group(1)) if m_cpu else None,
            boost_clock=f"{m_clk.group(1)} GHz" if m_clk else None,
            vram=max(caps) if caps else None, memory_type="Unified Memory",
            has_igpu=True, igpu_model=f"Apple {g_cores}-Core GPU" if g_cores else "Apple Integrated GPU",
            igpu_cores=g_cores, module=mod, platform="移動平台"
        )
        if m_bw: item["_bw"] = float(m_bw.group(1))
        merge_item(store, norm_key(mname), item, source="Wikipedia")
def run():
    cpu_store, gpu_store = {}, {}
    wp, gh = ".".join(["en", "wikipedia", "org"]), ".".join(["raw", "githubusercontent", "com"])
    for page in ["List of Apple silicon processors", "Apple M1", "Apple M2", "Apple M3", "Apple M4", "Apple M5"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_apple_wt(wt, cpu_store)
        except Exception: pass

    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            items = data if isinstance(data, list) else (data.get("results") or list(data.values()))
            for r in items:
                if not isinstance(r, dict): continue
                hw = pick(r, "gpu", "cpu", "device", "hardware", "name")
                model = (pick(r, "model", "modelname") or "").lower()
                tps = pick(r, "tg", "gen", "tokenspersec", "tps", "speed")
                if not hw or not tps: continue
                slot = "ai_q4_14b" if ("12b" in model or "14b" in model) else ("ai_q4_8b" if ("9b" in model or "8b" in model) else ("ai_q4_32b" in model or "26b" in model or "27b" in model) and "ai_q4_32b" or (("70b" in model or "35b" in model or "32b" in model) and "ai_q4_70b" or ""))
                if slot:
                    val = f"{float(re.search(r'\\d+(?:\\.\\d+)?', str(tps)).group(0)):.1f} t/s (實測)"
                    merge_item(cpu_store, norm_key(hw), new_item(name=hw, **{slot: val}), source="GitHub")
        except Exception: pass

    with open("cache_apple.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": list(cpu_store.values()), "gpu": list(gpu_store.values())}, f, ensure_ascii=False, indent=2)
    print(f"cache_apple.json 35 欄原子化合成完成: CPU {len(cpu_store)} 筆")

if __name__ == "__main__":
    run()