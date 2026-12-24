# ==================== [1/7] spec_utils.py: 匯入與 SCHEMA_58 唯一定義 ====================
import re, urllib.request

SCHEMA_58 = [
    "type", "brand", "series", "name", "platform",
    "source_github", "source_wikipedia", "source_openbenchmarking", "source_blender",
    "architecture", "isa", "codename", "die_layout", "die_layout2",
    "cores", "p_cores", "e_cores", "lp_cores", "core_layout", "threads",
    "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache",
    "socket", "process", "pcie", "pcie2", "pcie_lanes",
    "tdp", "max_turbo_power", "tjmax", "unlocked", "launch_date",
    "max_ram", "memory_channels", "memory_type", "max_memory_speed",
    "memory_type2", "max_memory_speed2", "bus_width", "bandwidth",
    "vram", "has_igpu", "igpu_model", "igpu_cores",
    "igpu_clock", "igpu_maxclock", "npu_ai",
    "cpu_score", "cpu_single_score", "gpu_score",
    "ai_q4_8b", "ai_q4_14b", "ai_q4_32b", "ai_q4_70b", "ai_sources",
]

BOOL_FIELDS = {
    "source_github", "source_wikipedia", "source_openbenchmarking",
    "source_blender", "has_igpu",
}

def new_item(**overrides):
    rec = {k: (False if k in BOOL_FIELDS else ({} if k == "ai_sources" else None)) for k in SCHEMA_58}
    for k, v in overrides.items():
        if k in rec and v is not None:
            rec[k] = v
    if not rec["core_layout"]:
        rec["core_layout"] = build_core_layout(rec["p_cores"], rec["e_cores"], rec["lp_cores"])
    return rec
# ==================== [1/7] spec_utils.py 結束 ====================

# ==================== [2/7] spec_utils.py: 基礎清理、容量保留與頻率格式化 ====================
def clean_val(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"n/a", "na", "none", "null", "not listed", "tbd", "-", "--"}:
        return None
    s = re.sub(r"[®™‡†*]", "", s)
    s = re.sub(r"^(Up to|Products formerly)\s+", "", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip() or None

def parse_int(val):
    s = clean_val(val)
    if not s:
        return None
    m = re.search(r"(\d+)", s.replace(",", ""))
    return int(m.group(1)) if m else None

def safe_float(val):
    s = clean_val(val)
    if not s:
        return 0.0
    m = re.search(r"(\d+(?:\.\d+)?)", s.replace(",", ""))
    return float(m.group(1)) if m else 0.0

def preserve_cap(val):
    s = clean_val(val)
    if not s:
        return None
    s = re.sub(r"\s*(Intel\s*Smart\s*Cache|Cache)\s*", "", s, flags=re.IGNORECASE).strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(KB|MB|GB|TB)", s, flags=re.IGNORECASE)
    if m:
        unit = m.group(2).upper()
        return f"{m.group(1)}{unit}" if unit in {"GB", "TB"} else f"{m.group(1)} {unit}"
    return s

def fmt_freq(val, default_unit="MHz"):
    s = clean_val(val)
    if not s:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(GHz|MHz)", s, flags=re.IGNORECASE)
    if m:
        unit = "GHz" if m.group(2).lower() == "ghz" else "MHz"
        return f"{m.group(1)} {unit}"
    m_num = re.search(r"^(\d+(?:\.\d+)?)$", s)
    return f"{m_num.group(1)} {default_unit}" if m_num else s
# ==================== [2/7] spec_utils.py 結束 ====================

# ==================== [3/7] spec_utils.py: 異構核心組合、雙記憶體與雙 PCIe 解析 ====================
def build_core_layout(p_cores, e_cores, lp_cores):
    parts = []
    p, e, lp = parse_int(p_cores) or 0, parse_int(e_cores) or 0, parse_int(lp_cores) or 0
    if p > 0:
        parts.append(f"{p}P")
    if e > 0:
        parts.append(f"{e}E")
    if lp > 0:
        parts.append(f"{lp}LP")
    return "+".join(parts) if parts else None

def parse_dual_memory(raw_mem_type, raw_mem_speed=None):
    combined = f"{clean_val(raw_mem_type) or ''} {clean_val(raw_mem_speed) or ''}".strip()
    pairs = re.findall(
        r"(LPDDR5X|LPDDR5|LPDDR4X|LPDDR4|GDDR7|GDDR6X|GDDR6|DDR5|DDR4|DDR3|HBM3e|HBM3|HBM2e)"
        r"[^0-9A-Za-z]{0,12}(\d{3,5})\s*(MT/s|MHz|Gbps)?",
        combined, flags=re.IGNORECASE
    )
    if pairs:
        m1_t, m1_s = pairs[0][0].upper(), f"{pairs[0][1]} {pairs[0][2] or 'MT/s'}"
        m2_t, m2_s = None, None
        for pt, ps, pu in pairs[1:]:
            if pt.upper() != m1_t or f"{ps} {pu or 'MT/s'}" != m1_s:
                m2_t, m2_s = pt.upper(), f"{ps} {pu or 'MT/s'}"
                break
        return m1_t, m1_s, m2_t, m2_s
    t_str, s_str = clean_val(raw_mem_type) or "", clean_val(raw_mem_speed) or ""
    t_only = re.findall(r"(LPDDR5X|LPDDR5|LPDDR4X|LPDDR4|GDDR7|GDDR6X|GDDR6|DDR5|DDR4|DDR3)", t_str, re.I)
    s_only = re.findall(r"(\d{3,5}\s*(?:MT/s|MHz|Gbps))", s_str, re.I)
    return (
        t_only[0].upper() if t_only else (t_str or None),
        s_only[0] if s_only else (s_str or None),
        t_only[1].upper() if len(t_only) > 1 else None,
        s_only[1] if len(s_only) > 1 else None,
    )

def parse_mem_max(raw_mem):
    m1_t, m1_s, _, _ = parse_dual_memory(raw_mem)
    return m1_t, m1_s
# ==================== [3/7] spec_utils.py 結束 ====================

# ==================== [4/7] spec_utils.py: 雙 PCIe 與雙晶片拓撲 (Die Layout) 解析 ====================
def parse_dual_pcie(raw_pcie):
    s = clean_val(raw_pcie)
    if not s:
        return None, None
    vers = re.findall(r"(?:PCIe\s*)?(\d+\.\d+)", s, flags=re.IGNORECASE)
    uniq = []
    for v in vers:
        lbl = f"PCIe {v}"
        if lbl not in uniq:
            uniq.append(lbl)
    if uniq:
        return uniq[0], (uniq[1] if len(uniq) > 1 else None)
    return s, None

def parse_die_layout(wiki_text):
    if not wiki_text:
        return None, None
    txt = str(wiki_text)
    m_ccd = re.search(r"(\d+)\s*(?:×|x)?\s*CCD\b", txt, flags=re.IGNORECASE)
    m_iod = re.search(r"(\d+)\s*(?:×|x)?\s*(?:c?IOD|I/O\s*die)\b", txt, flags=re.IGNORECASE)
    if m_ccd:
        return f"{m_ccd.group(1)} CCD", (f"{m_iod.group(1)} IOD" if m_iod else None)
    m_comp = re.search(r"(\d+)\s*(?:×|x)?\s*Compute\s*Tile", txt, flags=re.IGNORECASE)
    if m_comp:
        tiles = [f"1 {t}" for t in ("SoC", "GPU", "I/O") if re.search(rf"{re.escape(t)}\s*Tile", txt, re.I)]
        return f"{m_comp.group(1)} Compute Tile", ((" + ".join(tiles) + " Tile") if tiles else None)
    if re.search(r"\bmonolithic\b", txt, flags=re.IGNORECASE):
        return "1 Monolithic", None
    return None, None
# ==================== [4/7] spec_utils.py 結束 ====================

# ==================== [5/7] spec_utils.py: 平台分類、鍵值正規化與欄位萃取 ====================
def norm_key(name):
    s = re.sub(r"[®™‡†*]", "", str(name or "")).lower()
    s = re.sub(r"(?:@|\b)\s*\d+(?:\.\d+)?\s*(?:ghz|mhz)\b", " ", s)
    s = re.sub(r"(?:[-_\s]|\b)\d{3,4}(?:ghz|mhz)\b", " ", s)
    s = re.sub(r"\b\d{1,3}[-\s]*cores?\b", " ", s)
    s = re.sub(r"\b(processor|cpu|gpu|graphics|series|with|radeon|geforce|intel|amd|nvidia|apple|apu|edition)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)

def pick(d, *keys):
    if not isinstance(d, dict):
        return None
    lmap = {re.sub(r"[^a-z0-9]", "", str(k).lower()): v for k, v in d.items()}
    for k in keys:
        val = lmap.get(re.sub(r"[^a-z0-9]", "", k.lower()))
        if val is not None and str(val).strip() not in ("", "-", "N/A", "None", "null"):
            return str(val).strip()
    return None

def classify_platform(name, hint="", socket=""):
    blob = f"{name or ''} {hint or ''} {socket or ''}".lower()
    has_mobile = any(k in blob for k in ("mobile", "laptop", "notebook", "max-q", "handheld"))
    if any(k in blob for k in ("xeon", "epyc", "threadripper", "opteron", "quadro", "tesla",
                               "rtx pro", "radeon pro", "instinct", "sp3", "sp5", "sp6", "str5", "lga4677", "server")):
        return "伺服器及工作站"
    if "workstation" in blob and has_mobile:
        return "移動平台 / 伺服器及工作站"
    if "workstation" in blob:
        return "伺服器及工作站"
    if any(k in blob for k in ("mobile", "laptop", "notebook", "max-q", "apple m1", "apple m2", "apple m3", "apple m4")):
        if not re.search(r"\b(desktop|k|kf|ks|x|xt|x3d)\b", (name or "").lower()):
            return "移動平台"
    if re.search(r"\b\d{4,5}(?:h|hx|hs|u|p|g\d|v)\b", (name or "").lower()):
        return "移動平台"
    return "個人電腦"

def normalize_unlocked(val, name=""):
    s = clean_val(val)
    if s:
        if s.lower() in {"yes", "true", "1", "unlocked"}:
            return "Yes"
        if s.lower() in {"no", "false", "0", "locked"}:
            return "No"
    if re.search(r"(?:^|\b|\d)(?:K|KF|KS|XE|X|XT|X3D)\b", (name or "").strip()):
        return "Yes"
    return None
# ==================== [5/7] spec_utils.py 結束 ====================


# ==================== [6/7] spec_utils.py: 網路請求工具 ====================
def build_url(host, path, query=""):
    base = f"https://{host}{path}"
    return f"{base}?{query}" if query else base

def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiliconBench/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8-sig", errors="ignore")
# ==================== [6/7] spec_utils.py 結束 ====================

# ==================== [7/7] spec_utils.py: 智慧合併與 4 大 Source 標記更新 ====================
def apply_source_flag(item, source):
    src = str(source or "").lower()
    if "github" in src:
        item["source_github"] = True
    if "wiki" in src:
        item["source_wikipedia"] = True
    if "openbench" in src:
        item["source_openbenchmarking"] = True
    if "blender" in src:
        item["source_blender"] = True

def merge_item(store, key, incoming, source=None):
    if not key or not incoming:
        return
    apply_source_flag(incoming, source)
    if key not in store:
        store[key] = incoming
        return
    cur = store[key]
    for k in SCHEMA_58:
        if k in BOOL_FIELDS:
            cur[k] = bool(cur.get(k) or incoming.get(k))
        elif k == "ai_sources":
            cur.setdefault("ai_sources", {}).update(incoming.get("ai_sources") or {})
        elif cur.get(k) is None and incoming.get(k) is not None:
            cur[k] = incoming[k]
    if not cur.get("core_layout"):
        cur["core_layout"] = build_core_layout(cur.get("p_cores"), cur.get("e_cores"), cur.get("lp_cores"))
# ==================== [7/7] spec_utils.py 結束 ====================
