import re, urllib.request, urllib.parse

SCHEMA_27 = [
    "type", "brand", "series", "name", "source",
    "architecture", "codename", "cores", "threads",
    "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache",
    "tdp", "process", "socket", "tjmax", "pcie",
    "memory_type", "max_memory_speed", "has_igpu",
    "igpu_model", "igpu_cores", "igpu_clock", "module", "platform"
]

def norm_key(name):
    if not name: return ""
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", str(name).lower())
    for w in ["processor", "graphics", "laptop gpu", "desktop", "mobile", "with radeon", "dual edition", "apu", "cpu", "gpu"]:
        s = s.replace(w, " ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())

def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "SiliconBenchPro/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(host, path, query=""):
    base = f"https://{host}{path}"
    return f"{base}?{query}" if query else base

def pick(row, *keys):
    if not isinstance(row, dict): return ""
    clean = {re.sub(r"[^a-z0-9]", "", k.lower()): str(v).strip() for k, v in row.items() if v is not None}
    for k in keys:
        val = clean.get(re.sub(r"[^a-z0-9]", "", k.lower()), "")
        if val and val.lower() not in ("n/a", "none", "-", "—", "unknown", "tbd"):
            return val
    return ""
def parse_mem_max(row):
    raw_t = pick(row, "memorytype", "supportedmemory", "memorysupport", "memory")
    raw_s = pick(row, "memoryspeed", "maxmemoryspeed", "memoryclock", "systemmemoryspecification")
    raw_c = pick(row, "maxmemory", "maxmemorysize", "memorysize")
    raw_ch = pick(row, "memorychannels", "channels")
    blob = f"{raw_t} {raw_s}"
    mt = re.search(r"\b(LPDDR5X|LPDDR5|LPDDR4X|LPDDR4|DDR5|DDR4|DDR3|GDDR7|GDDR6X|GDDR6|HBM3e|HBM3)\b", blob, re.I)
    mtype = mt.group(1).upper() if mt else ""
    spds = [int(x) for x in re.findall(r"(\d{4,5})", blob) if 800 <= int(x) <= 36000]
    max_spd = max(spds) if spds else 0
    ch = int(re.sub(r"[^\d]", "", raw_ch) or 0)
    bw = f"{(ch * max_spd * 8 / 1000.0):.1f}" if (ch > 0 and max_spd > 0) else ""
    return raw_c, mtype, (f"{max_spd} MT/s" if max_spd else ""), bw

def merge_item(store, key, data, source=""):
    if not key: return
    if key not in store:
        store[key] = {k: (False if k == "has_igpu" else "") for k in SCHEMA_27}
    cur = store[key]
    for k, v in data.items():
        if v not in ("", None, False) and (k not in cur or cur[k] in ("", None, False)):
            cur[k] = v
    if cur.get("igpu_model") or data.get("has_igpu") is True:
        cur["has_igpu"] = True
    if source:
        srcs = [s.strip() for s in cur.get("source", "").split("+") if s.strip()]
        if source not in srcs:
            srcs.append(source)
        cur["source"] = " + ".join(srcs)
