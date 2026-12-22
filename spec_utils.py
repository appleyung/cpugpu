# ======== [1/2] 38 欄全獨立原子架構定義與型號鍵值標準化 ========
import re, urllib.request

SCHEMA_38 = [
    "type", "brand", "series", "name", "source",
    "architecture", "isa", "codename", "cores", "threads",
    "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache",
    "tdp", "process", "socket", "tjmax", "pcie",
    "vram", "max_ram", "bus_width", "memory_type", "max_memory_speed", "bandwidth",
    "has_igpu", "igpu_model", "igpu_cores", "igpu_clock", "module", "platform",
    "cpu_score", "gpu_score", "ai_qwen_9b", "ai_gemma4_12b", "ai_gemma4_26ba4b", "ai_qwen_35ba3b"
]

def new_item(**kwargs):
    item = {k: (False if k == "has_igpu" else None) for k in SCHEMA_38}
    for k, v in kwargs.items():
        if k in item and v not in ("", None): item[k] = v
    if item.get("igpu_model"): item["has_igpu"] = True
    return item

def norm_key(name):
    if not name: return ""
    s = str(name).lower()
    s = s.replace("™", " ").replace("®", " ").replace("(r)", " ").replace("(tm)", " ")
    s = re.sub(r"\[.*?\]|\(.*?\)", " ", s)
    s = re.sub(r"\b\d+(?:st|nd|rd|th)\s+gen\b", " ", s)
    s = re.sub(r"\b(?:with|w/)\s+radeon.*$", " ", s)
    s = re.sub(r"\b\d{1,3}[-\s]*core\b", " ", s)
    s = re.sub(r"\s+@\s+.*$", " ", s)
    for w in ["processor", "graphics", "laptop gpu", "desktop", "mobile", "dual edition", "embedded", "apu", "cpu", "gpu"]:
        s = s.replace(w, " ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())
# ======== [1/2] 38 欄結構定義結束 ========


# ======== [2/2] 網路抓取、容量換算與 38 欄合併工具 ========
def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "SiliconBenchPro/3.8 (https://github.com)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(host, path, query=""):
    return f"https://{host}{path}?{query}" if query else f"https://{host}{path}"

def pick(row, *keys):
    clean = {re.sub(r"[^a-z0-9]", "", k.lower()): str(v).strip() for k, v in row.items() if v is not None}
    for k in keys:
        val = clean.get(re.sub(r"[^a-z0-9]", "", k.lower()), "")
        if val and val.lower() not in ("n/a", "none", "-", "—", "unknown", "tbd"): return val
    return None

def parse_int(val):
    if val is None: return None
    m = re.search(r"(\d+)", str(val).replace(",", ""))
    return int(m.group(1)) if m else None

def parse_cap_gb(val):
    if val is None: return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(TB|GB|MB)?", str(val).replace(",", ""), re.I)
    if not m: return None
    num, unit = float(m.group(1)), (m.group(2) or "GB").upper()
    gb = num * 1024 if unit == "TB" else (num / 1024 if unit == "MB" else num)
    return int(round(gb)) if gb >= 1 else None

def parse_mem_max(text):
    if not text: return None, None
    types = re.findall(r"\b(LPDDR5X|LPDDR5|LPDDR4X|LPDDR4|DDR5|DDR4|DDR3|DDR2|GDDR7|GDDR6X|GDDR6|GDDR5X|GDDR5|HBM3e|HBM3|HBM2e|HBM2)\b", text, re.I)
    mtype = " / ".join(list(dict.fromkeys(t.upper() for t in types))) if types else None
    gbps = [float(v) for v in re.findall(r"\b(\d{1,2}(?:\.\d+)?)\s*Gbps\b", text, re.I) if 4 <= float(v) <= 64]
    if gbps: return mtype, f"{int(round(max(gbps) * 1000))} MT/s"
    pairs = [(int(v), u) for v, u in re.findall(r"\b(\d{3,5})\s*(MT/s|MHz)?\b", text, re.I) if 400 <= int(v) <= 36000]
    if not pairs: return mtype, None
    best_v, best_u = max(pairs, key=lambda x: x[0])
    return mtype, f"{best_v} {('MT/s' if best_u.lower() == 'mt/s' else 'MHz') if best_u else 'MT/s'}"

def merge_item(store, key, item, source=""):
    if not key: return
    if key not in store: store[key] = new_item()
    cur = store[key]
    for k in SCHEMA_38:
        if cur[k] in (None, False) and item.get(k) not in (None, False): cur[k] = item[k]
    if cur["igpu_model"] or item.get("has_igpu") is True: cur["has_igpu"] = True
    if source:
        srcs = [s.strip() for s in (cur["source"] or "").split("+") if s.strip()]
        if source not in srcs: srcs.append(source)
        cur["source"] = " + ".join(srcs)
# ======== [2/2] 網路抓取與合併工具結束 ========
