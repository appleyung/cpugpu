import json, re, urllib.parse
from spec_utils import norm_key, fetch_text, build_url, merge_item, pick

def run():
    store, gh, wp = {}, ".".join(["raw", "githubusercontent", "com"]), ".".join(["en", "wikipedia", "org"])
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            items = data if isinstance(data, list) else (data.get("gpus") or list(data.values()))
            for r in items:
                if not isinstance(r, dict): continue
                name = pick(r, "name", "model", "gpuname", "title")
                if not name or not any(k in name.lower() for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b100", "b200", "a100", "v100"]): continue
                vram, mtype, mbus = pick(r, "memorysizegb", "memorysize", "vram"), pick(r, "memorytype", "memtype"), pick(r, "memorybusbits", "memorybus", "buswidth")
                sh, bc = pick(r, "shadingunits", "shaders", "cudacores"), pick(r, "boostclockmhz", "boostclock", "baseclockmhz")
                merge_item(store, norm_key(name), {"name": name, "vram": vram, "memorytype": f"{mtype} ({mbus}-bit)" if (mtype and mbus) else mtype, "bandwidth": pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth"), "shaders": f"{sh} 核心 @ {bc} MHz" if (sh and bc) else (f"{sh} 核心" if sh else ""), "codename": pick(r, "architecture", "codename"), "pcie": pick(r, "businterface", "pcie"), "powerconnector": pick(r, "powerconnectors", "powerconnector"), "tdp": pick(r, "thermaldesignpowerw", "tdp"), "tier": pick(r, "generation", "category")}, source="GitHub")
        except Exception: pass

    try:
        u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": "List of Nvidia graphics processing units", "prop": "wikitext", "format": "json"}))
        wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
        for row_raw in re.split(r'\n\|-', wt):
            txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
            m_mod = re.search(r'\b((?:GeForce\s+(?:RTX|GTX)|RTX\s+PRO|Quadro|Tesla|H100|H200|B100|B200)[^|]{2,28})', txt, re.I)
            if not m_mod: continue
            mname = "NVIDIA " + re.sub(r'\s+', ' ', m_mod.group(1)).strip()
            m_vram, m_bw, m_tdp = re.search(r'(\d{1,3})\s*GB\s*(GDDR\dX?|HBM\dE?)', txt, re.I), re.search(r'(\d{2,4}(?:\.\d+)?)\s*GB/s', txt, re.I), re.search(r'(\d{2,3})\s*W\b', txt)
            merge_item(store, norm_key(mname), {"name": mname, "vram": m_vram.group(1) if m_vram else "", "memorytype": m_vram.group(2).upper() if m_vram else "", "bandwidth": m_bw.group(1) if m_bw else "", "tdp": m_tdp.group(1) if m_tdp else ""}, source="Wikipedia")
    except Exception: pass

    with open("cache_gpu_nvidia.json", "w", encoding="utf-8") as f: json.dump(list(store.values()), f, ensure_ascii=False, indent=2)
    print(f"cache_gpu_nvidia.json 雙源合成完成: {len(store)} 筆")

if __name__ == "__main__":
    run()
