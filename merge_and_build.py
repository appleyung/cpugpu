# ==================== [1/4] merge_and_build.py: AI 快取載入與全快取匯總 ====================
import csv, json, os, re
from spec_utils import (
    SCHEMA_58, BOOL_FIELDS, new_item, norm_key, safe_float,
    parse_int, build_core_layout, merge_item
)

def build_match_keys(raw_name, hw_type=""):
    base = re.sub(r"^(?:nvidia|amd|intel|apple)\s+(?:nvidia|amd|intel|apple)\b", lambda m: m.group(0).split()[0], str(raw_name or ""), flags=re.I)
    base = re.sub(r"\b(?:processor|cpu|apu|graphics|gpu)\b", " ", base, flags=re.I)
    k0 = norm_key(base)
    if not k0:
        return []
    k1 = re.sub(r"^(?:nvidia|amd|intel|apple)", "", k0)
    k2 = re.sub(r"^(?:geforce|radeon|arc|quadro|tesla|ryzen|core)", "", k1)
    k3 = re.sub(r"^(?:rtx|gtx|gt|rx|pro)", "", k2)
    tp = str(hw_type or "").lower()
    raw_keys = [k0, k1, k2] + ([k3] if len(k3) >= 4 else [])
    out = []
    for rk in raw_keys:
        if rk:
            tag = f"{tp}:{rk}" if tp else rk
            if tag not in out:
                out.append(tag)
    return out

def resolve_store_key(store, alias_idx, raw_name, hw_type=""):
    keys = build_match_keys(raw_name, hw_type)
    if not keys:
        return None
    primary = next((alias_idx[k] for k in keys if k in alias_idx), keys[0])
    for k in keys:
        alias_idx[k] = primary
    return primary

def load_ai_benchmarks_cache(store, alias_idx):
    if not os.path.exists("cache_ai_benchmarks.json"):
        return
    try:
        with open("cache_ai_benchmarks.json", "r", encoding="utf-8") as f:
            cache = json.load(f)
        for src_id, entries in cache.get("data", {}).items():
            for entry in (entries or []):
                hw_key, slot = entry.get("hardware_key"), entry.get("slot")
                tps = safe_float(entry.get("tps"))
                if not hw_key or not slot or tps <= 0:
                    continue
                target_k = next((alias_idx[k] for k in build_match_keys(hw_key, "CPU") + build_match_keys(hw_key, "GPU") if k in alias_idx), None)
                if not target_k or target_k not in store:
                    continue
                store[target_k].setdefault("ai_sources", {}).setdefault(src_id, {})[slot] = f"{tps:.1f} t/s"
                cur = store[target_k].get(slot)
                if cur is None or str(cur).startswith("("):
                    store[target_k][slot] = f"{tps:.1f} t/s"
    except Exception as e:
        print(f"⚠️ 載入 AI 基準快取失敗: {e}")

def load_all_caches():
    store, alias_idx, ob_cpu, bl_gpu, bl_norm = {}, {}, {}, {}, {}
    files = [
        ("cache_cpu_intel.json", "GitHub"), ("cache_cpu_amd.json", "GitHub"),
        ("cache_cpu_nvidia.json", "GitHub"), ("cache_apple.json", "GitHub"),
        ("cache_gpu.json", "GitHub"), ("cache_gpu_nvidia.json", "GitHub"),
        ("cache_gpu_amd.json", "GitHub"), ("cache_gpu_intel.json", "GitHub"),
    ]
    for fn, src in files:
        if not os.path.exists(fn):
            continue
        with open(fn, "r", encoding="utf-8") as f:
            raw = json.load(f)
        items = (raw.get("cpu", []) + raw.get("gpu", [])) if isinstance(raw, dict) else raw
        for it in (items or []):
            if not isinstance(it, dict) or not it.get("name"):
                continue
            if it.get("type") == "GPU" and any(x in it["name"].lower() for x in ["spark", "n1x", "gb10", "grace"]):
                continue
            k = resolve_store_key(store, alias_idx, it["name"], it.get("type") or "")
            if not k:
                continue
            prev_name = store[k].get("name") or "" if k in store else ""
            merge_item(store, k, it, source=it.get("source") or src)
            if len(it["name"]) > len(prev_name):
                store[k]["name"] = it["name"]
            if it.get("source_wikipedia"):
                store[k]["source_wikipedia"] = True
            if it.get("source_github"):
                store[k]["source_github"] = True
    load_ai_benchmarks_cache(store, alias_idx)
    if os.path.exists("cache_opensource_bench.json"):
        with open("cache_opensource_bench.json", "r", encoding="utf-8") as f:
            b = json.load(f)
            raw_cpu, raw_gpu = b.get("cpu", {}), b.get("gpu", {})
            for cname, cval in raw_cpu.items():
                tk = next((alias_idx[k] for k in build_match_keys(cname, "CPU") if k in alias_idx), None)
                if tk:
                    ob_cpu[tk] = cval
            # 修復：GPU 分數污染問題 - 只採用純 GPU 測試結果（無 CPU 負載）
            for gname, gval in raw_gpu.items():
                sc = gval.get("score") if isinstance(gval, dict) else gval
                tk = next((alias_idx[k] for k in build_match_keys(gname, "GPU") if k in alias_idx), None)
                if tk and safe_float(sc) > 0:
                    bl_gpu[tk] = max(bl_gpu.get(tk, 0), int(round(safe_float(sc))))
                nk = re.sub(r"\b(amd|intel|nvidia|graphics|gpu|eligible|capable|ready|tm)\b|[^a-z0-9]", "", gname.lower())
                if nk and safe_float(sc) > 0:
                    bl_norm[nk] = max(bl_norm.get(nk, 0), int(round(safe_float(sc))))
    return store, ob_cpu, bl_gpu, bl_norm
# ==================== [1/4] merge_and_build.py 結束 ====================


# ==================== [2/4] merge_and_build.py: 獨立頻寬計算與 AI 推論速度推算 ====================
def calc_bandwidth(item):
    if safe_float(item.get("bandwidth")) > 0:
        return safe_float(item["bandwidth"])
    nl = (item.get("name") or "").lower()
    spd = parse_int(item.get("max_memory_speed")) or 0
    mt = (item.get("memory_type") or "").upper()
    if item["type"] == "GPU":
        bus = parse_int(item.get("bus_width")) or 0
        if 1000 <= spd <= 3600 and "GDDR" in mt:
            spd *= 8
            item["max_memory_speed"] = f"{spd} MT/s"
        bw = round(bus * spd / 8000.0, 1) if (spd > 0 and bus > 0) else 0.0
        if bw > 0:
            item["bandwidth"] = f"({bw} GB/s)"
        return bw
    sk = (item.get("socket") or "").upper()
    if any(x in nl for x in ("apple m", "nvidia n1x", "nvidia gb10")):
        bw = 273.0 if ("n1x" in nl or "gb10" in nl) else (546.0 if ("m4 max" in nl or "m5 max" in nl) else (800.0 if "ultra" in nl else (400.0 if "max" in nl else (273.0 if "pro" in nl else 120.0))))
        item["bandwidth"] = f"({bw} GB/s)"
        return bw
    ch = parse_int(item.get("memory_channels")) or (12 if "SP5" in sk else (8 if any(x in sk for x in ["SP3", "SP6", "STR5", "STRX4"]) else (4 if any(x in sk for x in ["2066", "2011"]) else 2)))
    if spd <= 0:
        return 0.0
    bw = round(ch * spd * 8 / 1000.0, 1)
    item["bandwidth"] = f"({bw} GB/s)"
    return bw

def fill_ai_metrics(item):
    bw = calc_bandwidth(item)
    if bw <= 0:
        return
    eff = 0.80 if item["type"] == "GPU" else 0.65
    vram_gb = parse_int(item.get("vram")) or 0
    for col, wt_gb, min_v in [("ai_q4_8b", 5.5, 6), ("ai_q4_14b", 7.5, 8), ("ai_q4_32b", 3.2, 16), ("ai_q4_70b", 2.6, 22)]:
        if not item.get(col):
            warn = " 需分載RAM" if (item["type"] == "GPU" and 0 < vram_gb < min_v) else ""
            item[col] = f"({(bw * eff / wt_gb):.1f} t/s{warn})"
# ==================== [2/4] merge_and_build.py 結束 ====================

# ==================== [3/4] merge_and_build.py: OEM 規格繼承與內顯子集對齊 ====================
def inherit_oem_specs(item, cmap):
    has_core = item.get("cores") or item.get("boost_clock") or item.get("igpu_cores")
    if has_core:
        return
    toks = norm_key(item.get("name")).split()
    if len(toks) < 2:
        return
    for k, src in cmap.items():
        if src.get("type") == item.get("type") and src.get("brand") == item.get("brand") and all(t in k.split() for t in toks[-2:]):
            for col in SCHEMA_58:
                if col in {"name", "series", "ai_sources"} or col in BOOL_FIELDS:
                    continue
                if item.get(col) is None and src.get(col) is not None:
                    item[col] = src[col]
            break

def clean_igpu_model(raw):
    if not raw:
        return None
    s = re.sub(r"\s*\b(eligible|capable|ready)\b", "", str(raw), flags=re.I)
    return re.sub(r"\s+", " ", s).strip() or None

def lookup_igpu_score(item, bl_norm):
    ig = re.sub(r"\b(amd|intel|nvidia|graphics|gpu|eligible|capable|ready|tm)\b", "", str(item.get("igpu_model") or ""), flags=re.I)
    toks = [t for t in re.sub(r"[^a-z0-9]+", " ", ig.lower()).split() if t]
    if not toks:
        return None
    exact = "".join(toks)
    if exact in bl_norm:
        return bl_norm[exact]
    cands = [sc for k, sc in bl_norm.items() if all(t in k for t in toks) and (any(c.isdigit() for c in exact) or "irisxe" in exact)]
    return max(cands) if cands else None
# ==================== [3/4] merge_and_build.py 結束 ====================

# ==================== [4/4] merge_and_build.py: 品牌清理與 SCHEMA_58 多格式匯出 ====================
def detect_brand(name):
    s = str(name or "").lower()
    if any(k in s for k in ("amd", "ryzen", "epyc", "threadripper", "radeon", "athlon", "instinct", "firepro")):
        return "AMD"
    if any(k in s for k in ("nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "titan", "grace")):
        return "NVIDIA"
    if any(k in s for k in ("intel", "core", "xeon", "pentium", "celeron", "arc", "uhd", "iris")):
        return "Intel"
    return "Apple" if any(k in s for k in ("apple", "m1", "m2", "m3", "m4", "m5")) else "Other"

def clean_display_name(raw):
    s = re.sub(r"(?:@|\b)\s*\d+(?:\.\d+)?\s*(?:ghz|mhz)\b.*$", "", re.sub(r"[®™]", "", str(raw or "")), flags=re.I).strip()
    s = re.sub(r"\s+(?:Processor|CPU|APU)\b", "", s, flags=re.I)
    br = detect_brand(s)
    if br in ("AMD", "NVIDIA", "Intel", "Apple") and not s.lower().startswith(br.lower()):
        s = f"{br} {s}"
    s = re.sub(r"^(NVIDIA|AMD|Intel|Apple)\s+\1\b", r"\1", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()

def apply_ai_with_fallback(item):
    srcs = item.get("ai_sources") or {}
    for slot in ("ai_q4_8b", "ai_q4_14b", "ai_q4_32b", "ai_q4_70b"):
        real = next((d[slot] for d in srcs.values() if isinstance(d, dict) and d.get(slot)), None)
        if real:
            item[slot] = str(real).strip("()")
    fill_ai_metrics(item)

def run_build():
    store, ob_cpu, bl_gpu, bl_norm = load_all_caches()
    for k, sc_obj in ob_cpu.items():
        if k not in store:
            continue
        mc = sc_obj.get("multi", 0) if isinstance(sc_obj, dict) else int(sc_obj)
        sc = sc_obj.get("single", 0) if isinstance(sc_obj, dict) else 0
        merge_item(store, k, new_item(type="CPU", brand=store[k].get("brand"), name=store[k].get("name"), cpu_score=mc or None, cpu_single_score=sc or None), source="Blender")
    for k, val in bl_gpu.items():
        if k not in store or safe_float(val) <= 0:
            continue
        merge_item(store, k, new_item(type="GPU", brand=store[k].get("brand"), name=store[k].get("name"), gpu_score=int(round(safe_float(val)))), source="Blender")
    cmap = {k: v for k, v in store.items() if v.get("cores") or v.get("boost_clock") or v.get("igpu_cores")}
    igpu_plat = {}
    for it in store.values():
        if it.get("type") == "CPU" and it.get("igpu_model"):
            k = re.sub(r"\b(amd|intel|radeon|graphics|iris|xe|uhd|eligible|capable|ready|tm)\b|[^a-z0-9]", "", str(it["igpu_model"]).lower())
            if k:
                igpu_plat.setdefault(k, []).append(it.get("platform") or "")
    # 計算每個內顯型號的「多數平台」：出現次數最多的平台類別
    igpu_majority = {}
    for k, plats in igpu_plat.items():
        if not plats:
            continue
        from collections import Counter
        cnt = Counter(plats)
        # 取出現次數最多的平台（若有並列則取第一個）
        igpu_majority[k] = cnt.most_common(1)[0][0]
    merged_final, final_alias = {}, {}
    for k, item in store.items():
        inherit_oem_specs(item, cmap)
        disp = clean_display_name(item.get("name"))
        item["name"] = disp
        if item.get("igpu_model"):
            item["igpu_model"] = clean_igpu_model(item["igpu_model"])
        if item["type"] == "CPU" and not item.get("gpu_score"):
            sc = lookup_igpu_score(item, bl_norm)
            if sc:
                k = re.sub(r"\b(amd|intel|radeon|graphics|iris|xe|uhd|eligible|capable|ready|tm)\b|[^a-z0-9]", "", str(item.get("igpu_model") or "").lower())
                # 以「內顯型號本身」的多數平台為準，而非 CPU 卡片的平台
                majority_plat = igpu_majority.get(k)
                if majority_plat:
                    own_parts = [p for p in (item.get("platform") or "").split(" / ") if p]
                    # 若卡片平台不包含該內顯的多數平台，則加 [ ]
                    if not any(p == majority_plat for p in own_parts):
                        sc = f"[{sc}]"
            item["gpu_score"] = sc
        apply_ai_with_fallback(item)
        if not item.get("core_layout"):
            item["core_layout"] = build_core_layout(item.get("p_cores"), item.get("e_cores"), item.get("lp_cores"))
        mkeys = build_match_keys(disp, item.get("type") or "")
        fk = next((final_alias[mk] for mk in mkeys if mk in final_alias), mkeys[0] if mkeys else k)
        for mk in mkeys:
            final_alias[mk] = fk
        if fk in merged_final:
            prev_n = merged_final[fk].get("name") or ""
            merge_item(merged_final, fk, item)
            if len(disp) > len(prev_n):
                merged_final[fk]["name"] = disp
            for bcol in BOOL_FIELDS:
                if item.get(bcol):
                    merged_final[fk][bcol] = True
        else:
            merged_final[fk] = item
    final_items = [{col: it.get(col) for col in SCHEMA_58} for it in merged_final.values()]
    final_items.sort(key=lambda x: (-(safe_float(x.get("cpu_score")) or safe_float(x.get("gpu_score"))), x.get("name") or ""))
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(final_items, f, ensure_ascii=False, indent=2)
    with open("data.js", "w", encoding="utf-8") as f:
        f.write("window.__SILICONBENCH_DATA__ = ")
        json.dump(final_items, f, ensure_ascii=False)
        f.write(";")
    with open("data.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA_58)
        w.writeheader()
        w.writerows(final_items)
    print(f"=== SCHEMA_58 建庫完成！共匯出 {len(final_items)} 筆 ===")

if __name__ == "__main__":
    run_build()
# ==================== [4/4] merge_and_build.py 結束 ====================