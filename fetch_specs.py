import urllib.request, urllib.parse, json, csv, io, os, re

CACHE_FILE = "cache_specs.json"
PASSMARK_FILE = "cache_passmark.json"
HEADERS = {"User-Agent": "SiliconBenchBot/3.0 (https://github.com)"}

CPU_CSV_URLS = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

GPU_JSON_URLS = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

def norm_key(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s or "").lower().split("@")[0])
    x = re.sub(r'\bwith\s+radeon.*$', '', x)
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def fetch_text(url, timeout=45):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def merge_item(store, key, item):
    if not key:
        return
    clean = {k: str(v).strip() for k, v in item.items() if v is not None and str(v).strip() not in ["", "None", "null", "N/A", "na", "-"]}
    if not clean:
        return
    if key not in store:
        store[key] = clean
    else:
        for k, v in clean.items():
            if not store[key].get(k):
                store[key][k] = v

def pick(row, *keys):
    low_map = {re.sub(r'[^a-z0-9]+', '', str(k).lower()): v for k, v in row.items() if k}
    for kw in keys:
        ck = re.sub(r'[^a-z0-9]+', '', kw.lower())
        if ck in low_map and str(low_map[ck]).strip() not in ["", "None", "null", "N/A", "-"]:
            return str(low_map[ck]).strip()
    return ""

def load_github_cpus(cpu_store):
    for url in CPU_CSV_URLS:
        try:
            rows = list(csv.DictReader(io.StringIO(fetch_text(url))))
            for r in rows:
                name = pick(r, "name", "model", "processorname", "cpuname", "productname")
                if not name:
                    continue
                k = norm_key(name)
                cores = pick(r, "cores", "totalcores", "numcores", "cpucores")
                threads = pick(r, "threads", "totalthreads", "numthreads")
                bclk = pick(r, "baseclock", "processorbasefrequency", "basefrequency", "clock")
                mclk = pick(r, "boostclock", "maxturbofrequency", "maxboostclock", "turboclock")
                l2 = pick(r, "l2cache", "totall2cache", "l2")
                l3 = pick(r, "l3cache", "totall3cache", "cache", "l3")
                tdp = pick(r, "tdp", "processorbasepower", "defaulttdp", "thermaldesignpower")
                sock = pick(r, "socket", "cpusocket", "socketsupported", "package")
                arch = pick(r, "codename", "microarchitecture", "architecture", "family")
                pcie = pick(r, "pcie", "pciexpressrevision", "maxpciexpresslanes", "pcielanes")
                igpu = pick(r, "graphics", "processographics", "integratedgraphics", "igpu", "graphicsmodel")
                mem_ch = pick(r, "memorychannels", "maxmemorychannels")
                mem_spd = pick(r, "memoryspeed", "maxmemoryspeed", "memorytype")
                bw = ""
                if mem_ch and mem_spd:
                    ch_m, spd_m = re.search(r'\d+', mem_ch), re.search(r'\d{3,5}', mem_spd)
                    if ch_m and spd_m:
                        bw = f"{(int(ch_m.group(0)) * int(spd_m.group(0)) * 8 / 1000.0):.1f}"
                merge_item(cpu_store, k, {
                    "name": name, "cores": cores, "threads": threads, "baseclock": bclk, "boostclock": mclk,
                    "l2cache": l2, "l3cache": l3, "tdp": tdp, "socket": sock, "codename": arch,
                    "pcie": pcie, "igpu": igpu, "bandwidth": bw
                })
            print(f"CPU CSV 成功: {url.split('/')[-1]} -> {len(cpu_store)}")
        except Exception as e:
            print(f"CPU CSV 略過: {url.split('/')[-1]} ({e})")

def load_github_gpus(gpu_store):
    for url in GPU_JSON_URLS:
        try:
            data = json.loads(fetch_text(url))
            items = data if isinstance(data, list) else (data.get("gpus") or list(data.values()))
            for r in items:
                if not isinstance(r, dict):
                    continue
                name = pick(r, "name", "model", "gpuname", "title")
                if not name:
                    continue
                k = norm_key(name)
                vram = pick(r, "memorysizegb", "memorysize", "vram", "memory")
                mtype = pick(r, "memorytype", "memtype")
                mbus = pick(r, "memorybusbits", "memorybus", "buswidth")
                bw = pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth")
                shaders = pick(r, "shadingunits", "shaders", "cudacores", "cores")
                bclk = pick(r, "boostclockmhz", "boostclock", "baseclockmhz", "baseclock", "clock")
                cclk = f"{shaders} 核心 @ {bclk} MHz" if (shaders and bclk) else (f"{shaders} 核心" if shaders else (f"{bclk} MHz" if bclk else ""))
                merge_item(gpu_store, k, {
                    "name": name, "vram": vram,
                    "memorytype": f"{mtype} ({mbus}-bit)" if (mtype and mbus) else mtype,
                    "bandwidth": bw, "shaders": cclk,
                    "codename": pick(r, "architecture", "codename", "gpuname"),
                    "pcie": pick(r, "businterface", "pcie", "interface"),
                    "powerconnector": pick(r, "powerconnectors", "powerconnector", "connectors"),
                    "tdp": pick(r, "thermaldesignpowerw", "tdp", "boardpower"),
                    "tier": pick(r, "generation", "category", "tier")
                })
            print(f"GPU JSON 成功: {url.split('/')[-1]} -> {len(gpu_store)}")
        except Exception as e:
            print(f"GPU JSON 略過: {url.split('/')[-1]} ({e})")

def load_wikidata(cpu_store, gpu_store):
    sparql = """
    SELECT ?itemLabel ?cores ?clock ?tdp ?socketLabel ?archLabel ?vram WHERE {
      { ?item wdt:P31/wdt:P279* wd:Q5300. } UNION { ?item wdt:P31/wdt:P279* wd:Q183484. }
      OPTIONAL { ?item wdt:P1141 ?cores. }
      OPTIONAL { ?item wdt:P2144 ?clock. }
      OPTIONAL { ?item wdt:P7316 ?tdp. }
      OPTIONAL { ?item wdt:P1041 ?socket. }
      OPTIONAL { ?item wdt:P279 ?arch. }
      OPTIONAL { ?item wdt:P2928 ?vram. }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    } LIMIT 5000
    """
    try:
        url = "https://wikidata.org" + urllib.parse.quote(sparql)
        res = json.loads(fetch_text(url, timeout=60))
        for b in res.get("results", {}).get("bindings", []):
            name = b.get("itemLabel", {}).get("value", "")
            if not name or name.startswith("Q"):
                continue
            k = norm_key(name)
            vram = b.get("vram", {}).get("value", "")
            if vram or any(w in name.lower() for w in ["geforce", "radeon", "rtx", "gtx", "arc "]):
                merge_item(gpu_store, k, {"name": name, "vram": vram, "tdp": b.get("tdp", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
            else:
                clk = b.get("clock", {}).get("value", "")
                merge_item(cpu_store, k, {"name": name, "cores": b.get("cores", {}).get("value", ""), "baseclock": f"{clk} GHz" if clk else "", "tdp": b.get("tdp", {}).get("value", ""), "socket": b.get("socketLabel", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
        print(f"Wikidata 完成 -> CPU:{len(cpu_store)} GPU:{len(gpu_store)}")
    except Exception as e:
        print(f"Wikidata 略過: {e}")

def harvest_wikipedia_missing(cpu_store, gpu_store):
    if not os.path.exists(PASSMARK_FILE):
        return
    pm = json.load(open(PASSMARK_FILE, "r", encoding="utf-8"))
    queries = set()
    for name in list(pm.get("cpu", {}).keys()) + list(pm.get("gpu", {}).keys()):
        if norm_key(name) not in cpu_store and norm_key(name) not in gpu_store:
            m = re.search(r'(ryzen\s+(?:ai\s+max\+?|ai\s+\d|\d)|core\s+ultra\s+\d|core\s+i\d|epyc\s+\d{4}|xeon\s+\w+|geforce\s+rtx\s+\d{4}|radeon\s+rx\s+\d{4}|arc\s+[ab]\d{3})', name.lower())
            if m:
                queries.add(m.group(1).title())
    for q in list(queries)[:35]:
        try:
            s_url = "https://wikipedia.org" + urllib.parse.quote(q)
            s_res = json.loads(fetch_text(s_url, timeout=20))
            for hit in s_res.get("query", {}).get("search", []):
                title = hit.get("title", "")
                p_url = "https://wikipedia.org" + urllib.parse.quote(title)
                wt = json.loads(fetch_text(p_url, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
                for line in wt.splitlines():
                    if not line.startswith("|"):
                        continue
                    cells = [re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', '', c).strip() for c in line.split("||")]
                    if len(cells) < 4:
                        continue
                    row_txt = " ".join(cells)
                    m_mod = re.search(r'((?:Ryzen|Core|EPYC|Xeon|RTX|RX|Arc)[^|]{3,35})', row_txt, re.I)
                    if not m_mod:
                        continue
                    mname = m_mod.group(1).strip()
                    mk = norm_key(mname)
                    m_ct = re.search(r'(\d{1,3})\s*\((\d{1,3})\)', row_txt)
m_clk = re.findall(r'(\d+.\d+)\s*(?:GHz)?', row_txt)
m_tdp = re.search(r'(\d{2,3})\sW\b', row_txt)
m_vram = re.search(r'(\d{1,3})\sGB\s*(GDDR\dX?|HBM\dE?)', row_txt, re.I)
m_bw = re.search(r'(\d{3,4}(?:.\d+)?)\s*GB/s', row_txt, re.I)
if m_vram or any(w in mname.lower() for w in ["rtx", "rx ", "arc "]):
merge_item(gpu_store, mk, {
"name": mname,
"vram": m_vram.group(1) if m_vram else "",
"memorytype": m_vram.group(2) if m_vram else "",
"bandwidth": m_bw.group(1) if m_bw else "",
"tdp": m_tdp.group(1) if m_tdp else ""
})
elif m_ct:
merge_item(cpu_store, mk, {
"name": mname, "cores": m_ct.group(1), "threads": m_ct.group(2),
"baseclock": f"{m_clk[0]} GHz" if len(m_clk) >= 1 else "",
"boostclock": f"{m_clk[1]} GHz" if len(m_clk) >= 2 else "",
"tdp": m_tdp.group(1) if m_tdp else ""
})
except Exception:
pass
print(f"Wikipedia 動態規格表補齊完成 -> CPU:{len(cpu_store)} GPU:{len(gpu_store)}")
def run_fetch():
cpu_store, gpu_store = {}, {}
if os.path.exists(CACHE_FILE):
try:
old = json.load(open(CACHE_FILE, "r", encoding="utf-8"))
for r in old.get("cpu", []):
merge_item(cpu_store, norm_key(r.get("name", "")), r)
for r in old.get("gpu", []):
merge_item(gpu_store, norm_key(r.get("name", "")), r)
except Exception:
pass
load_github_cpus(cpu_store)
load_github_gpus(gpu_store)
load_wikidata(cpu_store, gpu_store)
harvest_wikipedia_missing(cpu_store, gpu_store)
out = {"cpu": list(cpu_store.values()), "gpu": list(gpu_store.values())}
with open(CACHE_FILE, "w", encoding="utf-8") as f:
json.dump(out, f, ensure_ascii=False, indent=2)
print(f"cache_specs.json 最終寫入: CPU {len(out['cpu'])} 筆 / GPU {len(out['gpu'])} 筆")
if name == "main":
run_fetch()