import json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick

def run():
    cpu_store, gpu_store = {}, {}
    wp, gh = ".".join(["en", "wikipedia", "org"]), ".".join(["raw", "githubusercontent", "com"])
    for page in ["List of Apple silicon processors", "Apple M3", "Apple M4"]:
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            for row_raw in re.split(r'\n\|-', wt):
                txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
                m_mod = re.search(r'\b(M[1-5](?:\s+(?:Pro|Max|Ultra))?)\b', txt)
                if not m_mod: continue
                mname = "Apple " + m_mod.group(1).strip()
                m_bw, m_clk = re.search(r'(\d{2,4}(?:\.\d+)?)\s*GB/s', txt, re.I), re.search(r'(\d+\.\d+)\s*GHz', txt, re.I)
                caps, m_gpu = [int(x) for x in re.findall(r'\b(\d{2,3})\s*GB\b', txt, re.I)], re.search(r'(\d{1,2})\s*-?\s*core\s*GPU', txt, re.I)
                merge_item(cpu_store, norm_key(mname), {"name": mname, "codename": f"Apple {m_mod.group(1)[:2]} Architecture", "boostclock": f"{m_clk.group(1)} GHz" if m_clk else "", "maxmemory": f"{max(caps)} GB" if caps else "", "memorytype": "Unified Memory", "bandwidth": m_bw.group(1) if m_bw else "", "igpu": f"Apple {m_gpu.group(1)}-Core GPU" if m_gpu else "Apple Integrated GPU"}, source="Wikipedia")
        except Exception: pass

    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            items = data if isinstance(data, list) else (data.get("results") or list(data.values()))
            for r in items:
                if not isinstance(r, dict): continue
                hw, model, tps = pick(r, "gpu", "cpu", "device", "hardware", "name"), pick(r, "model", "modelname").lower(), pick(r, "tg", "gen", "tokenspersec", "tps", "speed")
                if not hw or not tps: continue
                slot = "bench_12b" if "12b" in model else ("bench_9b" if ("9b" in model or "8b" in model) else ("bench_26b" if ("26b" in model or "27b" in model) else ("bench_35b" if ("35b" in model or "32b" in model) else "")))
                if slot: merge_item(cpu_store, norm_key(hw), {slot: tps}, source="GitHub")
        except Exception: pass

    with open("cache_apple.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": list(cpu_store.values()), "gpu": list(gpu_store.values())}, f, ensure_ascii=False, indent=2)
    print(f"cache_apple.json 雙源合成完成: CPU {len(cpu_store)} 筆")

if __name__ == "__main__":
    run()
