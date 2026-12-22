import urllib.request, urllib.parse, json, re

HEADERS = {"User-Agent": "SiliconBenchBot/1.0 (https://github.com; contact@github.com)"}

def norm_key(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s or "").lower().split("@")[0])
    x = re.sub(r'\bwith\s+radeon.*$', '', x)
    x = re.sub(r'\b(dual\s+edition|processor|graphics|apu|cpu|gpu|arm)\b', ' ', x)
    x = re.sub(r'\b\d+\s*core\b', '', x)
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def fetch_text(url, timeout=25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(host, path, query=""):
    return urllib.parse.urlunparse(("https", host, path, "", query, ""))

def merge_item(store, key, item, source="GitHub"):
    if not key: return
    clean = {k: str(v).strip() for k, v in item.items() if v is not None and str(v).strip() not in ["", "None", "null", "N/A", "na", "-"]}
    if not clean: return
    if key not in store:
        clean["source"] = source; store[key] = clean
    else:
        old_src = store[key].get("source", "")
        if source and source not in old_src: store[key]["source"] = f"{old_src} + {source}" if old_src else source
        for k, v in clean.items():
            if k != "source" and not store[key].get(k): store[key][k] = v

def pick(row, *keys):
    low_map = {re.sub(r'[^a-z0-9]+', '', str(k).lower()): v for k, v in row.items() if k}
    for kw in keys:
        ck = re.sub(r'[^a-z0-9]+', '', kw.lower())
        if ck in low_map and str(low_map[ck]).strip() not in ["", "None", "null", "N/A", "na", "-"]: return str(low_map[ck]).strip()
    return ""

def parse_mem_max(row):
    mem_txt = " | ".join(f"{k}: {v}" for k, v in row.items() if k and v and any(w in str(k).lower() for w in ["mem", "ddr", "channel", "bandwidth", "speed"]))
    caps = [int(float(x) * (1024 if u.upper() == "TB" else 1)) for x, u in re.findall(r'(\d+(?:\.\d+)?)\s*(GB|TB)\b', mem_txt, re.I)]
    max_cap = f"{max(caps)} GB" if caps else ""
    m_type = re.search(r'(DDR\d[A-Z]*|LPDDR\d[A-Z]*|HBM\d[A-Z]*|GDDR\d[A-Z]*)', mem_txt, re.I)
    chs = [int(x) for x in re.findall(r'channel[^:|]*:\s*(\d+)', mem_txt, re.I)]
    spds = [int(x) for x in re.findall(r'(?<!\d)(\d{4,5})(?!\d)', mem_txt) if 1600 <= int(x) <= 12800]
    m_bw = re.search(r'bw[^:|]*:\s*(\d+(?:\.\d+)?)', mem_txt, re.I)
    top_spd, ch_n = (max(spds) if spds else 0), (max(chs) if chs else 2)
    bw = m_bw.group(1) if m_bw else (f"{(ch_n * top_spd * 8 / 1000.0):.1f}" if (ch_n > 0 and top_spd > 0) else "")
    return max_cap, (m_type.group(1).upper() if m_type else ""), (f"{top_spd} MT/s" if top_spd > 0 else ""), bw
