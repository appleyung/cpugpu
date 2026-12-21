import urllib.request, urllib.parse, json, csv, io, os, re

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "SiliconBenchBot/1.0 (https://github.com)"}

def norm_key(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s).lower().split("@")[0])
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "with", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))

def fetch_csv(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return list(csv.DictReader(io.StringIO(resp.read().decode("utf-8", errors="ignore"))))

def merge_item(store, key, item):
    if not key: return
    if key not in store:
        store[key] = item
    else:
        for k, v in item.items():
            if v and not store[key].get(k):
                store[key][k] = v

def fetch_wikidata_specs(cpu_store, gpu_store):
    sparql = """
    SELECT ?itemLabel ?cores ?threads ?clock ?boost ?tdp ?socketLabel ?archLabel ?vram WHERE {
      { ?item wdt:P31/wdt:P279* wd:Q5300. } UNION { ?item wdt:P31/wdt:P279* wd:Q183484. }
      OPTIONAL { ?item wdt:P1141 ?cores. }
      OPTIONAL { ?item wdt:P2144 ?clock. }
      OPTIONAL { ?item wdt:P7316 ?tdp. }
      OPTIONAL { ?item wdt:P1041 ?socket. }
      OPTIONAL { ?item wdt:P279 ?arch. }
      OPTIONAL { ?item wdt:P2928 ?vram. }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    } LIMIT 4000
    """
    wd_base = "".join(map(chr, [104,116,116,112,115,58,47,47,113,117,101,114,121,46,119,105,107,105,100,97,116,97,46,111,114,103,47,115,112,97,114,113,108,63,102,111,114,109,97,116,61,106,115,111,110,38,113,117,101,114,121,61]))
    url = wd_base + urllib.parse.quote(sparql)
    for b in res.get("results", {}).get("bindings", []):
        name = b.get("itemLabel", {}).get("value", "")
        if not name or name.startswith("Q"): continue
        k = norm_key(name)
        vram = b.get("vram", {}).get("value", "")
        if vram or any(w in name.lower() for w in ["geforce", "radeon", "rtx", "gtx", "arc "]):
            merge_item(gpu_store, k, {"name": name, "vram": vram, "tdp": b.get("tdp", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
        else:
            clk = b.get("clock", {}).get("value", "")
            merge_item(cpu_store, k, {"name": name, "cores": b.get("cores", {}).get("value", ""), "baseclock": f"{clk} GHz" if clk else "", "tdp": b.get("tdp", {}).get("value", ""), "socket": b.get("socketLabel", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
import urllib.request, urllib.parse, json, csv, io, os, re

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "SiliconBenchBot/1.0 (https://github.com)"}

def norm_key(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s).lower().split("@")[0])
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "with", "graphics", "apu", "cpu", "gpu", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))

def fetch_csv(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return list(csv.DictReader(io.StringIO(resp.read().decode("utf-8", errors="ignore"))))

def merge_item(store, key, item):
    if not key: return
    if key not in store:
        store[key] = item
    else:
        for k, v in item.items():
            if v and not store[key].get(k):
                store[key][k] = v

def fetch_wikidata_specs(cpu_store, gpu_store):
    sparql = """
    SELECT ?itemLabel ?cores ?threads ?clock ?boost ?tdp ?socketLabel ?archLabel ?vram WHERE {
      { ?item wdt:P31/wdt:P279* wd:Q5300. } UNION { ?item wdt:P31/wdt:P279* wd:Q183484. }
      OPTIONAL { ?item wdt:P1141 ?cores. }
      OPTIONAL { ?item wdt:P2144 ?clock. }
      OPTIONAL { ?item wdt:P7316 ?tdp. }
      OPTIONAL { ?item wdt:P1041 ?socket. }
      OPTIONAL { ?item wdt:P279 ?arch. }
      OPTIONAL { ?item wdt:P2928 ?vram. }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    } LIMIT 4000
    """
    url = "https://wikidata.org" + urllib.parse.quote(sparql)
    res = fetch_json(url)
    for b in res.get("results", {}).get("bindings", []):
        name = b.get("itemLabel", {}).get("value", "")
        if not name or name.startswith("Q"): continue
        k = norm_key(name)
        vram = b.get("vram", {}).get("value", "")
        if vram or any(w in name.lower() for w in ["geforce", "radeon", "rtx", "gtx", "arc "]):
            merge_item(gpu_store, k, {"name": name, "vram": vram, "tdp": b.get("tdp", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
        else:
            clk = b.get("clock", {}).get("value", "")
            merge_item(cpu_store, k, {"name": name, "cores": b.get("cores", {}).get("value", ""), "baseclock": f"{clk} GHz" if clk else "", "tdp": b.get("tdp", {}).get("value", ""), "socket": b.get("socketLabel", {}).get("value", ""), "codename": b.get("archLabel", {}).get("value", "")})
