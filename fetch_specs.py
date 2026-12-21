import urllib.request, urllib.parse, json, csv, io, os, re
from concurrent.futures import ThreadPoolExecutor

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "SiliconBenchBot/8.0 (https://github.com)"}

def norm_key(s):
    x = re.sub(r'\s+0\s*mhz\b', '', str(s or "").lower().split("@")[0])
    x = re.sub(r'\bwith\s+radeon.*$', '', x)
    x = re.sub(r'\b\d+\s*core\b', '', x)
    for w in ["amd", "intel", "nvidia", "geforce", "radeon", "processor", "graphics", "apu", "cpu", "gpu", "arm", "(r)", "(tm)", "®", "™"]:
        x = x.replace(w, " ")
    return re.sub(r'[^a-z0-9]+', '', x)

def fetch_text(url, timeout=30):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def build_url(host, path, query=""):
    return urllib.parse.urlunparse(("https", host, path, "", query, ""))

def merge_item(store, key, item):
    if not key: return
    clean = {k: str(v).strip() for k, v in item.items() if v is not None and str(v).strip() not in ["", "None", "null", "N/A", "na", "-"]}
    if not clean: return
    if key not in store: store[key] = clean
    else:
        for k, v in clean.items():
            if not store[key].get(k): store[key][k] = v

def pick(row, *keys):
    low_map = {re.sub(r'[^a-z0-9]+', '', str(k).lower()): v for k, v in row.items() if k}
    for kw in keys:
        ck = re.sub(r'[^a-z0-9]+', '', kw.lower())
        if ck in low_map and str(low_map[ck]).strip() not in ["", "None", "null", "N/A", "-"]:
            return str(low_map[ck]).strip()
    return ""

def parse_pm_cpu(name):
    try:
        pm_host = ".".join(["www", "cpubenchmark", "net"])
        html = fetch_text(build_url(pm_host, "/cpu.php", urllib.parse.urlencode({"cpu": name})), timeout=12)
        c = re.search(r'Cores:\s*</strong>\s*(\d+)', html, re.I)
        t = re.search(r'Threads:\s*</strong>\s*(\d+)', html, re.I)
        bc = re.search(r'Clockspeed:\s*</strong>\s*([\d.]+\s*GHz)', html, re.I)
        mc = re.search(r'Turbo Speed:\s*</strong>\s*([\d.]+\s*GHz)', html, re.I)
        tdp = re.search(r'Typical TDP:\s*</strong>\s*([\d.]+\s*W)', html, re.I)
        sock = re.search(r'Socket:\s*</strong>\s*([^<\n]+)', html, re.I)
        l2 = re.search(r'L2 Cache:\s*</strong>\s*([^<\n]+)', html, re.I)
        l3 = re.search(r'L3 Cache:\s*</strong>\s*([^<\n]+)', html, re.I)
        igpu = re.search(r'Description:\s*</strong>\s*([^<\n]+)', html, re.I)
        cn = int(c.group(1)) if c else 0
        ccd = str(max(1, (cn + 7) // 8)) if (cn > 0 and not re.search(r'\d{4}(g|ge|hs|hx|h|u)\b', name.lower())) else ""
        return {"name": name, "cores": c.group(1) if c else "", "threads": t.group(1) if t else "", "ccd": ccd, "baseclock": bc.group(1) if bc else "", "boostclock": mc.group(1) if mc else "", "tdp": tdp.group(1) if tdp else "", "socket": sock.group(1).strip() if sock else "", "l2cache": l2.group(1).strip() if l2 else "", "l3cache": l3.group(1).strip() if l3 else "", "igpu": igpu.group(1).strip() if igpu else ""}
    except Exception: return {}
def fetch_amd_cpus():
    res, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    try:
        for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, "/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv")))):
            name = pick(r, "name", "model", "processorname")
            if not name: continue
            cores, threads = pick(r, "ofcpucores", "numberofcores", "cores"), pick(r, "ofthreads", "numberofthreads", "threads")
            arch, l3 = pick(r, "codename", "microarchitecture", "architecture", "family"), pick(r, "l3cache", "totall3cache", "cache")
            cn = int(re.sub(r'[^\d]', '', cores) or 0)
            dense = any(k in (name + " " + arch).lower() for k in ["bergamo", "siena", "dense", "4c", "5c"])
            ccd = str(max(1, (cn + (15 if dense else 7)) // (16 if dense else 8))) if (cn > 0 and not re.search(r'\d{4}(g|ge|hs|hx|h|u)\b', name.lower())) else ""
            ch_raw, spd_raw = pick(r, "memorychannels", "maxofmemorychannels"), pick(r, "maxmemoryspeed", "systemmemoryspecification")
            mtype, max_mem = pick(r, "systemmemorytype", "memorytype"), pick(r, "maxmemory", "maxmemorysize")
            ch_m = re.search(r'\d+', ch_raw)
            spds = [int(x) for x in re.findall(r'\b(\d{4})\b', spd_raw) if 1600 <= int(x) <= 9600]
            top_spd = max(spds) if spds else 0
            bw = f"{(int(ch_m.group(0)) * top_spd * 8 / 1000.0):.1f}" if (ch_m and top_spd > 0) else ""
            p_ver, p_lane = pick(r, "pciexpressversion", "pcie"), pick(r, "nativepcielanestotalusable", "pcielanes")
            pcie_str = f"{p_ver} ({p_lane})" if (p_ver and p_lane) else (p_ver or p_lane)
            merge_item(res, norm_key(name), {"name": name, "cores": cores, "threads": threads, "ccd": ccd, "baseclock": pick(r, "baseclock", "clock"), "boostclock": pick(r, "boostclock", "maxboostclock"), "l1cache": pick(r, "l1cache", "totall1cache"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": l3, "tdp": pick(r, "defaulttdp", "tdp"), "socket": pick(r, "cpusocket", "socket"), "codename": arch, "pcie": pcie_str, "igpu": pick(r, "graphicsmodel", "graphics"), "maxmemory": max_mem, "memorytype": mtype, "memoryspeed": f"{top_spd} MT/s" if top_spd > 0 else spd_raw, "bandwidth": bw})
    except Exception as e: print(f"AMD CSV 略過: {e}")
    if os.path.exists("cache_passmark.json"):
        pm_cpus = json.load(open("cache_passmark.json", "r", encoding="utf-8")).get("cpu", {})
        miss = [n for n in pm_cpus if ("amd" in n.lower() or "ryzen" in n.lower() or "epyc" in n.lower()) and norm_key(n) not in res][:30]
        with ThreadPoolExecutor(max_workers=8) as ex:
            for it in ex.map(parse_pm_cpu, miss):
                if it.get("name"): merge_item(res, norm_key(it["name"]), it)
    return res

def fetch_intel_cpus():
    res, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/intel-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/ampere-cpus.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p)))):
                name = pick(r, "name", "model", "processorname")
                if not name: continue
                arch = re.sub(r'^products\s+formerly\s+', '', pick(r, "codename", "microarchitecture", "architecture"), flags=re.I)
                is_tile = any(k in (name + " " + arch).lower() for k in ["core ultra", "arrow lake", "meteor lake", "lunar lake", "granite rapids", "sierra forest"])
                tile = "1 Compute Tile" if (is_tile and "xeon" not in name.lower()) else ("Multi-Compute Tile" if is_tile else "")
                ch_raw, spd_raw = pick(r, "maxofmemorychannels", "memorychannels"), pick(r, "maxmemoryspeed", "memorytypes", "memoryspeed")
                max_mem = pick(r, "maxmemorysize", "maxmemory")
                mtype = re.search(r'(DDR\d[A-Z]*|LPDDR\d[A-Z]*)', spd_raw, re.I)
                ch_m = re.search(r'\d+', ch_raw)
                spds = [int(x) for x in re.findall(r'\b(\d{4})\b', spd_raw) if 1600 <= int(x) <= 9600]
                top_spd = max(spds) if spds else 0
                bw = f"{(int(ch_m.group(0)) * top_spd * 8 / 1000.0):.1f}" if (ch_m and top_spd > 0) else ""
                merge_item(res, norm_key(name), {"name": name, "cores": pick(r, "totalcores", "numberofcores", "cores"), "threads": pick(r, "totalthreads", "numberofthreads", "threads"), "tile": tile, "baseclock": pick(r, "processorbasefrequency", "baseclock", "clock"), "boostclock": pick(r, "maxturbofrequency", "boostclock"), "l1cache": pick(r, "l1cache", "totall1cache"), "l2cache": pick(r, "l2cache", "totall2cache"), "l3cache": pick(r, "cache", "l3cache", "totall3cache"), "tdp": pick(r, "processorbasepower", "tdp"), "socket": pick(r, "socketsupported", "socket"), "codename": arch, "pcie": pick(r, "pciexpressrevision", "maxpciexpresslanes", "pcie"), "igpu": pick(r, "processographics", "graphics"), "maxmemory": max_mem, "memorytype": mtype.group(1).upper() if mtype else "", "memoryspeed": f"{top_spd} MT/s" if top_spd > 0 else spd_raw, "bandwidth": bw})
        except Exception as e: print(f"Intel 通道略過: {e}")
    return res
def fetch_apple_silicon():
    res, wp = {}, ".".join(["en", "wikipedia", "org"])
    try:
        u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": "List of Apple silicon processors", "prop": "wikitext", "format": "json"}))
        wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
        for row_raw in re.split(r'\n\|-', wt):
            txt = re.sub(r'<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}', ' ', row_raw.replace("\n|", " | ").replace("||", " | "))
            m_mod = re.search(r'\b(M\d(?:\s+(?:Pro|Max|Ultra))?)\b', txt)
            if not m_mod: continue
            mname = "Apple " + m_mod.group(1).strip()
            m_bw, m_clk = re.search(r'(\d{2,4}(?:\.\d+)?)\s*GB/s', txt, re.I), re.search(r'(\d+\.\d+)\s*GHz', txt, re.I)
            m_mem, m_gpu = re.search(r'(\d{2,3})\s*GB\s*(LPDDR\dX?)', txt, re.I), re.search(r'(\d{1,2})\s*-?\s*core\s*GPU', txt, re.I)
            merge_item(res, norm_key(mname), {"name": mname, "codename": f"Apple {m_mod.group(1)[:2]} Architecture", "boostclock": f"{m_clk.group(1)} GHz" if m_clk else "", "maxmemory": f"{m_mem.group(1)} GB" if m_mem else "", "memorytype": m_mem.group(2).upper() if m_mem else "Unified Memory", "bandwidth": m_bw.group(1) if m_bw else "", "igpu": f"Apple {m_gpu.group(1)}-Core GPU" if m_gpu else "Apple Integrated GPU"})
    except Exception as e: print(f"Apple 通道略過: {e}")
    return res

def fetch_all_gpus():
    res, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    for p in ["/PloraAI/gpu-database/main/data/all.json", "/RightNow-AI/RightNow-GPU-Database/main/data/all-gpus.json", "/voidful/gpu-info-api/master/gpu.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            items = data if isinstance(data, list) else (data.get("gpus") or list(data.values()))
            for r in items:
                if not isinstance(r, dict): continue
                name = pick(r, "name", "model", "gpuname", "title")
                if not name: continue
                vram, mtype, mbus = pick(r, "memorysizegb", "memorysize", "vram"), pick(r, "memorytype", "memtype"), pick(r, "memorybusbits", "memorybus", "buswidth")
                sh, bc = pick(r, "shadingunits", "shaders", "cudacores"), pick(r, "boostclockmhz", "boostclock", "baseclockmhz")
                merge_item(res, norm_key(name), {"name": name, "vram": vram, "memorytype": f"{mtype} ({mbus}-bit)" if (mtype and mbus) else mtype, "bandwidth": pick(r, "memorybandwidthgbs", "memorybandwidth", "bandwidth"), "shaders": f"{sh} 核心 @ {bc} MHz" if (sh and bc) else (f"{sh} 核心" if sh else ""), "codename": pick(r, "architecture", "codename"), "pcie": pick(r, "businterface", "pcie"), "powerconnector": pick(r, "powerconnectors", "powerconnector"), "tdp": pick(r, "thermaldesignpowerw", "tdp"), "tier": pick(r, "generation", "category")})
        except Exception as e: print(f"GPU 通道略過 {p.split('/')[-1]}: {e}")
    return res

def fetch_llm_benchmarks():
    res, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json"]:
        try:
            data = json.loads(fetch_text(build_url(gh, p)))
            items = data if isinstance(data, list) else (data.get("results") or list(data.values()))
            for r in items:
                if not isinstance(r, dict): continue
                hw, model, tps = pick(r, "gpu", "cpu", "device", "hardware", "name"), pick(r, "model", "modelname").lower(), pick(r, "tg", "gen", "tokenspersec", "tps", "speed")
                if not hw or not tps: continue
                slot = "bench_12b" if "12b" in model else ("bench_9b" if ("9b" in model or "8b" in model) else ("bench_26b" if ("26b" in model or "27b" in model) else ("bench_35b" if ("35b" in model or "32b" in model) else "")))
                if slot: merge_item(res, norm_key(hw), {slot: tps})
        except Exception: pass
    return res

def run_fetch():
    cpu_store, gpu_store = {}, {}
    with ThreadPoolExecutor(max_workers=5) as ex:
        f_amd, f_intel, f_apple, f_gpu, f_bench = ex.submit(fetch_amd_cpus), ex.submit(fetch_intel_cpus), ex.submit(fetch_apple_silicon), ex.submit(fetch_all_gpus), ex.submit(fetch_llm_benchmarks)
        for store in [f_amd.result(), f_intel.result(), f_apple.result()]:
            for k, item in store.items(): merge_item(cpu_store, k, item)
        for k, item in f_gpu.result().items(): merge_item(gpu_store, k, item)
        for k, b in f_bench.result().items():
            if k in gpu_store: merge_item(gpu_store, k, b)
            if k in cpu_store: merge_item(cpu_store, k, b)
    out = {"cpu": list(cpu_store.values()), "gpu": list(gpu_store.values())}
    with open(CACHE_FILE, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"五通道同步完成: CPU {len(out['cpu'])} 筆 / GPU {len(out['gpu'])} 筆")

if __name__ == "__main__":
    run_fetch()
