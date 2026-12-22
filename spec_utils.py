import re, urllib.request

SCHEMA_33 = [
    "type", "brand", "series", "name", "source",
    "architecture", "codename", "cores", "threads",
    "boost_clock", "base_clock", "l1_cache", "l2_cache", "l3_cache",
    "tdp", "process", "socket", "tjmax", "pcie",
    "memory_type", "max_memory_speed", "has_igpu",
    "igpu_model", "igpu_cores", "igpu_clock", "module", "platform",
    "cpu_score", "gpu_score", "ai_q4_8b", "ai_q4_14b", "ai_q4_32b", "ai_q4_70b"
]

def new_item(**kwargs):
    item = {k: (False if k == "has_igpu" else None) for k in SCHEMA_33}
    for k, v in kwargs.items():
        if k in item and v not in ("", None):
            item[k] = v
    if item.get("igpu_model"):
        item["has_igpu"] = True
    return item

def norm_key(name):
    if not name: return ""
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", str(name).lower())
    for w in ["processor", "graphics", "laptop gpu", "desktop", "mobile", "with radeon", "dual edition", "apu", "cpu", "gpu"]:
        s = s.replace(w, " ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())

def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "SiliconBenchPro/3.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(host, path, query=""):
    return f"https://{host}{path}?{query}" if query else f"https://{host}{path}"

