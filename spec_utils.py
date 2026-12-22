import re, json, urllib.request, urllib.parse

SCHEMA_27 = [
    "type", "brand", "series", "name", "source",
    "architecture", "codename", "cores", "threads",
    "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache",
    "tdp", "process", "socket", "tjmax", "pcie",
    "memory_type", "max_memory_speed", "has_igpu",
    "igpu_model", "igpu_cores", "igpu_clock", "module", "platform"
]

def empty_spec(hw_type="CPU", brand="", name="", source=""):
    item = {k: None for k in SCHEMA_27}
    item.update({"type": hw_type, "brand": brand, "name": name, "source": source, "has_igpu": False})
    return item

def norm_key(name):
    if not name:
        return ""
    s = str(name).lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    for w in ["processor", "graphics", "laptop gpu", "desktop", "mobile", "with radeon", "dual edition", "apu", "cpu", "gpu"]:
        s = s.replace(w, " ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())

def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "SiliconBenchPro/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(base, params):
    return f"{base}?{urllib.parse.urlencode(params)}"
def parse_num(val, as_float=False):
    if val is None:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", str(val).replace(",", ""))
    if not m:
        return None
    return float(m.group(1)) if as_float else int(float(m.group(1)))

def parse_mem_max(text):
    if not text:
        return None, None
    s = str(text)
    m_type = re.search(r"\b(LPDDR5X|LPDDR5|LPDDR4X|LPDDR4|DDR5|DDR4|DDR3|GDDR7|GDDR6X|GDDR6|GDDR5X|GDDR5|HBM3e|HBM3|HBM2e|HBM2)\b", s, re.I)
    speeds = [int(x) for x in re.findall(r"(\d{4,5})\s*(?:MT/s|MHz|Mbps)?", s)]
    valid_speeds = [x for x in speeds if 800 <= x <= 36000]
    mem_type = m_type.group(1).upper() if m_type else None
    max_spd = f"{max(valid_speeds)} MT/s" if valid_speeds else None
    return mem_type, max_spd

def pick(*vals):
    for v in vals:
        if v not in (None, "", "N/A", "-", "None", False):
            return v
    return None

def merge_item(base, extra):
    out = dict(base)
    for k in SCHEMA_27:
        if out.get(k) in (None, "", "N/A", "-") and extra.get(k) not in (None, "", "N/A", "-"):
            out[k] = extra[k]
    if extra.get("has_igpu") is True or out.get("igpu_model"):
        out["has_igpu"] = True
    if base.get("source") and extra.get("source") and extra["source"] not in base["source"]:
        out["source"] = f"{base['source']} + {extra['source']}"
    return out
