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
    """載入 AI 基準測試快取並合併到 store，建立 ai_sources 多來源結構"""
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
                
                # 初始化 ai_sources 結構（如果尚未存在）
                if "ai_sources" not in store[hw_key]:
                    store[hw_key]["ai_sources"] = {}
                
                # 如果沒有指定 slot，嘗試從硬體名稱推斷（通常無法推斷，留給前端處理）
                if not slot:
                    # 先跳過，讓 fill_ai_metrics 用公式推算
                    continue
                
                # 合併實測數據到 ai_sources（不加括號）
                if src_id not in store[hw_key]["ai_sources"]:
                    store[hw_key]["ai_sources"][src_id] = {}
                
                # 將 tps 存入對應的 slot
                store[hw_key]["ai_sources"][src_id][slot] = f"{tps:.1f} t/s"
                
                # 同時更新標準欄位（優先級：實測 > 推算）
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


# ======== [3/4] 載入開源快取、OEM 規格繼承與內顯/AI 推算引擎 ========
def inherit_oem_specs(item, cmap):
    if item.get("cores") or item.get("boost_clock"): return
    toks = norm_key(item.get("name")).split()
    if len(toks) < 2: return
    for k, src in cmap.items():
        if src.get("type") == item.get("type") and src.get("brand") == item.get("brand") and all(t in k.split() for t in toks[-2:]):
            for col in ("architecture", "isa", "codename", "cores", "threads", "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache", "tdp", "process", "socket", "tjmax", "pcie", "vram", "max_ram", "bus_width", "has_igpu", "igpu_model", "igpu_cores", "igpu_clock", "module", "platform"):
                if item.get(col) in (None, False) and src.get(col) not in (None, False): item[col] = src[col]
            if not item.get("memory_type") and src.get("memory_type"): item["memory_type"] = f"({src['memory_type'].strip('()')})"
            if not item.get("max_memory_speed") and src.get("max_memory_speed"): item["max_memory_speed"] = f"({src['max_memory_speed'].strip('()')})"
            if not item.get("bandwidth") and src.get("bandwidth"): item["bandwidth"] = f"({src['bandwidth'].strip('()')})"
            break

def lookup_igpu_score(ig_model, cpu_name, bl_norm):
    if not ig_model: return None
    nk = re.sub(r"[^a-z0-9]", "", ig_model.lower())
    if nk in bl_norm: return bl_norm[nk]
    m = re.search(r"(\d{3,4})", nk)
    if m:
        for k, sc in bl_norm.items():
            if m.group(1) in k and any(b in k for b in ("uhd", "iris", "radeon", "arc", "hd")): return f"({sc})"
    return None

def load_all_caches():
    store, ob_cpu, bl_gpu, bl_norm = {}, {}, {}, {}
    for fn, src in [("cache_cpu_intel.json", "GitHub"), ("cache_cpu_amd.json", "GitHub"), ("cache_cpu_nvidia.json", "GitHub"), ("cache_apple.json", "GitHub"), ("cache_gpu.json", "GitHub"), ("cache_gpu_nvidia.json", "GitHub"), ("cache_gpu_amd.json", "GitHub"), ("cache_gpu_intel.json", "GitHub")]:
        try:
            with open(fn, "r", encoding="utf-8") as f:
                for it in json.load(f):
                    k = norm_key(it.get("name"))
                    if k: merge_item(store, k, it, source=it.get("source") or src)
        except Exception: pass
    try:
        with open("cache_opensource_bench.json", "r", encoding="utf-8") as f:
            b = json.load(f); ob_cpu, bl_gpu = b.get("cpu", {}), b.get("gpu", {})
            bl_norm = {re.sub(r"[^a-z0-9]", "", k): v for k, v in bl_gpu.items()}
    except Exception: pass
    for afn in [".cache/ai_benchmarks.json", "cache_ai_llama.json"]:
        try:
            with open(afn, "r", encoding="utf-8") as f:
                raw = json.load(f); items = raw.values() if isinstance(raw, dict) else raw
                for it in items:
                    k = norm_key(it.get("name") or it.get("device"))
                    if k in store: merge_item(store, k, it, source="llama.cpp")
        except Exception: pass
    return store, ob_cpu, bl_gpu, bl_norm
# ======== [3/4] 載入開源快取與規格繼承引擎結束 ========



# ======== [4/4] 品牌/顯示名稱動態解析、開源跑分合併與 38 欄匯出 ========
def detect_brand(name):
    s = str(name or "").lower()
    if any(k in s for k in ("amd", "ryzen", "epyc", "threadripper", "radeon", "athlon", "instinct", "firepro")): return "AMD"
    if any(k in s for k in ("nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "titan", "grace")): return "NVIDIA"
    if any(k in s for k in ("intel", "core", "xeon", "pentium", "celeron", "arc", "uhd", "iris")): return "Intel"
    return "Apple" if any(k in s for k in ("apple", "m1", "m2", "m3", "m4", "m5")) else "Other"

def clean_display_name(raw):
    s = re.sub(r"\s+@\s+.*$", "", re.sub(r"[®™]", "", str(raw or ""))).strip()
    s = re.sub(r"\s+(?:Processor|CPU|APU)\b", "", s, flags=re.I)
    br = detect_brand(s)
    if br in ("AMD", "NVIDIA", "Intel", "Apple") and not s.lower().startswith(br.lower()): s = f"{br} {s}"
    return re.sub(r"\s+", " ", s).strip()

def apply_ai_with_fallback(item):
    srcs = item.get("ai_sources") or {}
    llama_real = srcs.get("llamacpp_discussions") or srcs.get("llama_cpp")
    if isinstance(llama_real, dict):
        for slot in ("ai_q4_8b", "ai_q4_14b", "ai_q4_32b", "ai_q4_70b"):
            if llama_real.get(slot): item[slot] = str(llama_real[slot]).strip("()")
    bw = safe_float(item.get("bandwidth"))
    if bw > 0:
        eff = 0.80 if item.get("type") == "GPU" else 0.65
        for slot, gb in [("ai_q4_8b", 5.5), ("ai_q4_14b", 8.2), ("ai_q4_32b", 16.5), ("ai_q4_70b", 22.0)]:
            if not item.get(slot): item[slot] = f"({round(bw * eff / gb, 1)})"

def run_build():
    store, ob_cpu, bl_gpu, bl_norm = load_all_caches()
    for pm_name, sc_obj in ob_cpu.items():
        k = norm_key(pm_name)
        if not k: continue
        mc = sc_obj.get("multi", 0) if isinstance(sc_obj, dict) else int(sc_obj)
        sc = sc_obj.get("single", 0) if isinstance(sc_obj, dict) else 0
        merge_item(store, k, new_item(type="CPU", brand=detect_brand(pm_name), name=clean_display_name(pm_name), cpu_score=mc or None, cpu_single_score=sc or None), source="OpenBenchmarking")
    for gpu_name, sc in bl_gpu.items():
        k = norm_key(gpu_name)
        if not k: continue
        merge_item(store, k, new_item(type="GPU", brand=detect_brand(gpu_name), name=clean_display_name(gpu_name), gpu_score=int(sc)), source="Blender")
    cmap, final_items = {k: v for k, v in store.items() if v.get("cores") or v.get("boost_clock")}, []
    for k, item in store.items():
        inherit_oem_specs(item, cmap)
        if item["type"] == "CPU":
            mc, sc, cr = safe_float(item.get("cpu_score")), safe_float(item.get("cpu_single_score")), safe_float(item.get("cores")) or 1
            if mc > 0 and sc <= 0: item["cpu_single_score"] = f"({int(round(mc / (cr ** 0.72)))})"
            if not item.get("gpu_score") and item.get("igpu_model"): item["gpu_score"] = lookup_igpu_score(item["igpu_model"], item["name"], bl_norm)
        apply_ai_with_fallback(item)
        final_items.append({col: item.get(col) for col in SCHEMA_38})
    final_items.sort(key=lambda x: (-(safe_float(x.get("cpu_score")) or safe_float(x.get("gpu_score"))), x.get("name") or ""))
    with open("data.json", "w", encoding="utf-8") as f: json.dump(final_items, f, ensure_ascii=False, indent=2)
    with open("data.js", "w", encoding="utf-8") as f: f.write("window.__SILICONBENCH_DATA__ = "); json.dump(final_items, f, ensure_ascii=False); f.write(";")
    with open("data.csv", "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, fieldnames=SCHEMA_38); w.writeheader(); w.writerows(final_items)
    print(f"=== 100% 開源建庫完成！共匯出 {len(final_items)} 筆硬體至 data.json 與 data.csv ===")

if __name__ == "__main__": run_build()
# ======== [4/4] 建庫腳本結束 ========
