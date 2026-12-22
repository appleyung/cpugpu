# ======== [1/4] 38 欄資料匯總、OpenBenchmarking llama.cpp 實測與 PassMark 映射 ========
import csv, json, os, re
from spec_utils import SCHEMA_38, new_item, norm_key, fetch_text, build_url, pick, parse_int, parse_cap_gb, merge_item

def safe_float(val):
    if val is None: return 0.0
    m = re.search(r"(\d+(?:\.\d+)?)", str(val).replace(",", ""))
    return float(m.group(1)) if m else 0.0

def load_ai_real_bench(store):
    gh, ob = ".".join(["raw", "githubusercontent", "com"]), ".".join(["openbenchmarking", "org"])
    for path in ["/test/pts/llama-cpp", "/embed.php?i=pts/llama-cpp"]:
        try:
            html = fetch_text(build_url(ob, path), timeout=15)
            for m in re.finditer(r"((?:NVIDIA|AMD|Intel|Apple)[^<>\n]{4,36}?)\s*(?:<[^>]+>\s*)+(\d{1,3}(?:\.\d+)?)\s*(?:Tokens/sec|t/s)", html, re.I):
                k, tps = norm_key(m.group(1)), float(m.group(2))
                if k in store and 1.0 <= tps <= 600.0 and not store[k].get("ai_q4_8b"): store[k]["ai_q4_8b"] = f"{tps:.1f} t/s"
        except Exception: pass
    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p), timeout=15))
            for r in (data if isinstance(data, list) else (data.get("results") or list(data.values()))):
                if not isinstance(r, dict): continue
                hw, mod, tps = pick(r, "gpu", "cpu", "device", "hardware", "name"), (pick(r, "model", "modelname", "gguf") or "").lower(), safe_float(pick(r, "tg", "gen", "tokenspersec", "tps", "speed"))
                if not hw or tps <= 0: continue
                slot = "ai_q4_8b" if any(x in mod for x in ["8b", "9b"]) else ("ai_q4_14b" if any(x in mod for x in ["12b", "14b"]) else ("ai_q4_32b" if any(x in mod for x in ["26b", "27b", "32b", "a4b"]) else ("ai_q4_70b" if any(x in mod for x in ["35b", "70b", "a3b"]) else "")))
                if slot and norm_key(hw) in store and not store[norm_key(hw)].get(slot): store[norm_key(hw)][slot] = f"{tps:.1f} t/s"
        except Exception: pass

def load_ai_benchmarks_cache(store):
    """載入 AI 基準測試快取並合併到 store"""
    if not os.path.exists("cache_ai_benchmarks.json"):
        return
    try:
        with open("cache_ai_benchmarks.json", "r", encoding="utf-8") as f:
            cache = json.load(f)
        
        # 為每個來源建立獨立欄位 (ai_sources)
        for src_id, entries in cache.get("data", {}).items():
            if not entries: continue
            for entry in entries:
                hw_key = entry.get("hardware_key")
                if not hw_key or hw_key not in store: continue
                
                tps = entry.get("tps", 0)
                slot = entry.get("slot")  # 可能為 None，需動態判斷
                
                # 如果沒有指定 slot，嘗試從硬體名稱推斷（通常無法推斷，留給前端處理）
                if not slot:
                    # 先跳過，讓 fill_ai_metrics 用公式推算
                    continue
                
                # 合併實測數據（不加括號）
                cur_val = store[hw_key].get(slot)
                if cur_val is None or str(cur_val).startswith("("):
                    store[hw_key][slot] = f"{tps:.1f} t/s"
    except Exception as e:
        print(f"⚠️ 載入 AI 基準快取失敗: {e}")

def load_all_caches():
    store = {}
    for fname in ["cache_cpu_amd.json", "cache_cpu_intel.json", "cache_cpu_nvidia.json", "cache_gpu_amd.json", "cache_gpu_nvidia.json", "cache_gpu_intel.json", "cache_apple.json"]:
        if not os.path.exists(fname): continue
        with open(fname, "r", encoding="utf-8") as f: data = json.load(f)
        for it in ((data.get("cpu", []) + data.get("gpu", [])) if isinstance(data, dict) else data):
            if not isinstance(it, dict) or not it.get("name"): continue
            if it.get("type") == "GPU" and any(x in it["name"].lower() for x in ["spark", "n1x", "gb10", "grace"]): continue
            merge_item(store, norm_key(it["name"]), it, source=it.get("source") or "GitHub")
            if it.get("_bw"): store[norm_key(it["name"])]["_bw"] = it["_bw"]
    load_ai_real_bench(store)
    load_ai_benchmarks_cache(store)  # ← 新增：載入 AI 基準測試快取
    pm_cpu, pm_gpu, pm_gpu_norm = {}, {}, {}
    if os.path.exists("cache_passmark.json"):
        with open("cache_passmark.json", "r", encoding="utf-8") as f:
            pm = json.load(f); pm_cpu, pm_gpu = pm.get("cpu", {}), pm.get("gpu", {})
            pm_gpu_norm = {norm_key(k): v for k, v in pm_gpu.items() if norm_key(k)}
    return store, pm_cpu, pm_gpu, pm_gpu_norm
# ======== [1/4] 匯總讀取結束 ========

# ======== [2/4] 獨立頻寬欄位 (bandwidth)、GDDR等效速率修正與 MoE AI Q4 計算 ========
def lookup_igpu_score(igpu_model, cpu_name, pm_gpu_norm):
    if not igpu_model: return None
    cpu_short = re.sub(r"^(amd|intel|apple)\s+", "", cpu_name, flags=re.I).strip()
    cpu_base = re.sub(r"\s+(dual\s+edition|x3d2?|pro)\b", "", cpu_short, flags=re.I).strip()
    for cand in [f"{igpu_model} {cpu_name}", f"Radeon {cpu_short}", f"Radeon {cpu_base}", f"Intel {cpu_short}", f"Intel {cpu_base}", igpu_model]:
        k = norm_key(cand)
        if k in pm_gpu_norm: return int(pm_gpu_norm[k])
    short_k = norm_key(cpu_base)
    if short_k:
        for k, sc in pm_gpu_norm.items():
            if short_k in k: return int(sc)
    m_series = re.search(r"\b(radeon\s+r[56789]|radeon\s+\d{3}m|uhd\s+graphics\s+\d{3}|iris\s+xe)\b", igpu_model, re.I)
    if m_series:
        cands = [sc for k, sc in pm_gpu_norm.items() if norm_key(m_series.group(1)) in k]
        if cands: return f"({sorted(cands)[len(cands) // 2]})"
    return None

def calc_bandwidth(item):
    if safe_float(item.get("bandwidth")) > 0: return safe_float(item["bandwidth"])
    nl, spd, mt = (item.get("name") or "").lower(), parse_int(item.get("max_memory_speed")) or 0, (item.get("memory_type") or "").upper()
    if item["type"] == "GPU":
        bus = parse_int(item.get("bus_width")) or 0
        if 1000 <= spd <= 3600 and "GDDR" in mt: spd *= 8; item["max_memory_speed"] = f"{spd} MT/s"
        bw = round(bus * spd / 8000.0, 1) if (spd > 0 and bus > 0) else 0.0
        if bw > 0: item["bandwidth"] = f"({bw} GB/s)"
        return bw
    sk = (item.get("socket") or "").upper()
    if "apple m" in nl or "nvidia n1x" in nl or "nvidia gb10" in nl:
        item["memory_type"] = item.get("memory_type") or "(Unified Memory)"
        item["max_memory_speed"] = item.get("max_memory_speed") or ("(9400 MT/s)" if ("n1x" in nl or "gb10" in nl) else ("(8533 MT/s)" if any(x in nl for x in ["m4", "m5"]) else "(7500 MT/s)"))
        bw = 273.0 if ("n1x" in nl or "gb10" in nl) else (546.0 if ("m4 max" in nl or "m5 max" in nl) else (800.0 if "ultra" in nl else (400.0 if "max" in nl else (273.0 if "pro" in nl else 120.0))))
        item["bandwidth"] = f"({bw} GB/s)"; return bw
    if not sk and "epyc" in nl: sk = "SP5" if re.search(r"\b9\d{3}", nl) else "SP3"
    if not sk and "threadripper" in nl: sk = "STR5" if re.search(r"\b[79]\d{3}", nl) else "STRX4"
    if not spd:
        spd = 6000 if "SP5" in sk else (5200 if "STR5" in sk else (3200 if any(x in sk for x in ["SP3", "SP6", "STRX4"]) else (5600 if any(k in nl for k in ["ryzen 9 9", "ryzen 7 9", "ryzen 5 9", "core ultra 2"]) or any(x in sk for x in ["AM5", "1851"]) else (5200 if any(k in nl for k in ["ryzen 9 7", "ryzen 7 7", "ryzen 5 7", "i9-14", "i7-14", "i9-13", "i7-13"]) or "1700" in sk else (2400 if "FP4" in sk else (3200 if any(x in sk for x in ["AM4", "1200", "1151", "2066", "FM2"]) else (1866 if "AM3" in sk else (1600 if any(x in sk for x in ["1150", "1155", "1156", "2011", "1366"]) else (1333 if "775" in sk else (800 if any(x in sk for x in ["AM2", "SOCKET P"]) else 0))))))))))
    if spd <= 0: return 0.0
    ch = 12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "STR5", "STRX4"]) else (4 if any(x in sk for x in ["2066", "2011"]) else 2))
    if not item.get("max_memory_speed"): item["max_memory_speed"] = f"({spd} MT/s)"
    if not item.get("memory_type"): item["memory_type"] = "(DDR5 / DDR4)" if "1700" in sk else ("(DDR3 / DDR2)" if "775" in sk else ("(DDR5)" if spd >= 4800 else ("(DDR4)" if spd >= 2133 else ("(DDR3)" if spd >= 1066 else "(DDR2)"))))
    bw = round(ch * spd * 8 / 1000.0, 1); item["bandwidth"] = f"({bw} GB/s)"; return bw

def fill_ai_metrics(item):
    bw = calc_bandwidth(item)
    if bw <= 0: return
    eff, vram = (0.80 if item["type"] == "GPU" else 0.65), (item.get("vram") or 0)
    for col, wt_gb, min_v in [("ai_q4_8b", 5.5, 6), ("ai_q4_14b", 7.5, 8), ("ai_q4_32b", 3.2, 16), ("ai_q4_70b", 2.6, 22)]:
        if not item.get(col): item[col] = f"({(bw * eff / wt_gb):.1f} t/s{' 需分載RAM' if (item['type'] == 'GPU' and 0 < vram < min_v) else ''})"
# ======== [2/4] 獨立頻寬與 AI 指標結束 ========


# ======== [3/4] 名稱清洗、獨立 ISA 欄位寫入與網路語意平台繼承 ========
from spec_utils import classify_platform

def clean_display_name(name):
    s = re.sub(r"\[.*?\]", " ", str(name)).replace("™", "").replace("®", "")
    s = re.sub(r"\s*@\s*\d+(?:\.\d+)?\s*[GM]Hz.*$", "", s, flags=re.I)
    s = re.sub(r"\b\d+(?:st|nd|rd|th)\s+Gen\b|\bAPU\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:\d{1,3}|Dual|Quad|Six|Eight|Ten|Twelve|Sixteen)[-\s]*Core(?:\s+Processor)?\b", "", s, flags=re.I)
    return " ".join(s.split())

def detect_brand(name):
    n = name.lower()
    if "apple" in n: return "Apple"
    if any(k in n for k in ["amd", "ryzen", "epyc", "threadripper", "radeon", "rx ", "instinct"]) or re.search(r"\ba(?:4|6|8|10|12)-\d{4}", n): return "AMD"
    if any(k in n for k in ["nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "h100", "h200", "b200", "n1x", "gb10", "grace"]): return "NVIDIA"
    return "Intel" if any(k in n for k in ["intel", "core ", "xeon", "pentium", "celeron", "arc "]) else "Other"

def detect_isa(item):
    blob = f"{item.get('brand','')} {item.get('name','')} {item.get('architecture','')}".lower()
    if any(k in blob for k in ["apple", "grace", "vera", "n1x", "gb10", "arm", "snapdragon", "cortex"]) or re.search(r"\bn1\b", blob): return "ARM64"
    if any(k in blob for k in ["pentium iii", "pentium 4", "athlon xp", "sempron", "x86-32"]): return "x86-32"
    return "x86-64" if item.get("type") == "CPU" else None

def inherit_oem_specs(oem_item, cmap):
    nl = oem_item["name"].lower()
    m_c = re.search(r"\b(\d{1,2})[-\s]*Core\b", oem_item["name"], re.I)
    if m_c and not oem_item.get("cores"): oem_item["cores"] = oem_item["threads"] = int(m_c.group(1))
    base_name = re.sub(r"\s*\([^)]*\)", "", oem_item["name"]).strip()
    parent = cmap.get(norm_key(base_name))
    if not parent:
        m_code = re.search(r"\b(m\d(?:\s+(?:pro|max|ultra))?|i[3579]-\d{4,5}[a-z0-9]*|ultra\s+[579]\s+\d{3}[a-z]*|ryzen\s+[3579]\s+\d{4}[a-z]*|a(?:4|6|8|10|12)-\d{4}[a-z]*|fx-\d{4}[a-z]*|(?:qx|q|e|t)\d{4})\b", base_name, re.I)
        if m_code: parent = next((v for k, v in cmap.items() if norm_key(m_code.group(1)) in k), None)
    if parent:
        for k in SCHEMA_38:
            if oem_item[k] in (None, False) and parent.get(k) not in (None, False) and k not in ("name", "source", "cpu_score", "gpu_score"):
                oem_item[k] = parent[k]
    if not oem_item.get("isa"): oem_item["isa"] = detect_isa(oem_item)
    if not oem_item.get("platform") or oem_item["platform"] == "個人電腦":
        oem_item["platform"] = classify_platform(oem_item.get("platform"), oem_item.get("name"), oem_item.get("series"), oem_item.get("socket"))
# ======== [3/4] 獨立 ISA 與繼承結束 ========

# ======== [4/4] PassMark 雙向映射、OEM 繼承與 38 欄建庫匯出 ========
def run_build():
    store, pm_cpu, pm_gpu, pm_gpu_norm = load_all_caches()
    for pm_name, sc in pm_cpu.items():
        if any(x in pm_name.lower() for x in ["spark", "n1x", "gb10"]) and "gpu" in pm_name.lower(): continue
        k = norm_key(pm_name)
        if k in store:
            merge_item(store, k, new_item(cpu_score=int(sc)), source="PassMark")

    for pm_name, sc in pm_gpu.items():
        if any(x in pm_name.lower() for x in ["spark", "n1x", "gb10", "grace"]): continue
        k = norm_key(pm_name)
        if k in store:
            merge_item(store, k, new_item(gpu_score=int(sc)), source="PassMark")

    cmap = {k: v for k, v in store.items() if v.get("cores") or v.get("boost_clock")}
    final_items = []
    for k, item in store.items():
        if item.get("_bw") and not item.get("bandwidth"): item["bandwidth"] = f"{item['_bw']} GB/s"
        item.pop("_bw", None)
        inherit_oem_specs(item, cmap)
        if item["type"] == "CPU" and not item.get("gpu_score") and item.get("igpu_model"):
            item["gpu_score"] = lookup_igpu_score(item["igpu_model"], item["name"], pm_gpu_norm)
        fill_ai_metrics(item)
        final_items.append({col: item.get(col) for col in SCHEMA_38})

    final_items.sort(key=lambda x: (-(safe_float(x.get("cpu_score")) or safe_float(x.get("gpu_score"))), x.get("name") or ""))
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(final_items, f, ensure_ascii=False, indent=2)
    # 同步產出 data.js（JSONP 形式），供本機 file:// 雙擊開啟時以 <script> 注入（fetch 在 file:// 會被 CORS 封鎖）
    with open("data.js", "w", encoding="utf-8") as f:
        f.write("window.__SILICONBENCH_DATA__ = ")
        json.dump(final_items, f, ensure_ascii=False)
        f.write(";")
    with open("data.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA_38)
        w.writeheader()
        w.writerows(final_items)
    print(f"=== 38 欄建庫完成！共匯出 {len(final_items)} 筆硬體至 data.json 與 data.csv ===")

if __name__ == "__main__":
    run_build()
# ======== [4/4] 建庫腳本結束 ========
