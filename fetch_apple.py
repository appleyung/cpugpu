# ==================== [1/2] fetch_apple.py: Apple Silicon 58 欄解析器 ====================
import csv, io, json, re, urllib.parse
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, pick, parse_int,
    preserve_cap, fmt_freq, parse_dual_memory, merge_item
)

def build_apple_cpu(name, cores=None, gpu_cores=None, bw=None, mem_txt=None, proc=None, clk=None, p_c=None, e_c=None):
    nl = name.lower()
    m_gen = re.search(r"\bm(\d+)\b", nl)
    gen = m_gen.group(1) if m_gen else "1"
    plat = "伺服器及工作站" if "ultra" in nl else "移動平台"
    m1_t, m1_s, m2_t, m2_s = parse_dual_memory(mem_txt or "LPDDR5")
    caps = [preserve_cap(x) for x in re.findall(r"\b(\d{2,3}\s*GB)\b", mem_txt or "", re.I)]
    max_cap = max(caps, key=lambda c: parse_int(c) or 0, default=None)
    npu_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:trillion\s*operations|TOPS)", mem_txt or "", re.I)
    return new_item(
        type="CPU", brand="Apple", series=f"M{gen} Series", name=name, platform=plat,
        architecture=f"Apple M{gen}", isa="ARM64", die_layout="2 Die" if "ultra" in nl else "1 Monolithic",
        die_layout2="UltraFusion" if "ultra" in nl else None,
        cores=cores, p_cores=p_c, e_cores=e_c, threads=cores, boost_clock=fmt_freq(clk, "GHz"),
        process=proc, socket="SoC (BGA)", pcie="Thunderbolt 5" if int(gen) >= 4 else "Thunderbolt 4",
        unlocked="No", max_ram=max_cap, memory_type=m1_t or "LPDDR5", max_memory_speed=m1_s,
        memory_type2=m2_t, max_memory_speed2=m2_s, bandwidth=f"{bw} GB/s" if bw else None,
        has_igpu=True, igpu_model=f"{name} GPU", igpu_cores=f"{gpu_cores} GPU Cores" if gpu_cores else None,
        npu_ai=f"{npu_m.group(1)} TOPS" if npu_m else None
    )

def parse_apple_csv_row(r):
    if "apple" not in f"{r.get('brand','')} {r.get('name','')} {r.get('model','')}".lower():
        return None, None
    nm = pick(r, "name", "model")
    if not nm or not re.search(r"\bm\d\b", nm, re.I):
        return None, None
    if not nm.lower().startswith("apple"):
        nm = f"Apple {nm}"
    it = build_apple_cpu(
        nm, cores=parse_int(pick(r, "cores")), gpu_cores=parse_int(pick(r, "gpucores")),
        bw=pick(r, "bandwidth"), mem_txt=f"{pick(r, 'maxmemory')} {pick(r, 'memorytype')} {pick(r, 'memoryspeed')}",
        proc=pick(r, "process"), clk=pick(r, "boostclock", "baseclock")
    )
    return norm_key(nm), it
# ==================== [1/2] fetch_apple.py 結束 ====================


# ==================== [2/2] fetch_apple.py: Wikipedia 與開源 AI 實測動態合成 ====================
def parse_apple_wt_dynamic(wt, store):
    for row_raw in re.split(r"\n\|-", wt):
        txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
        m_mod = re.search(r"\b(M\d(?:\s+(?:Pro|Max|Ultra))?)\b", txt)
        if not m_mod:
            continue
        nm = f"Apple {re.sub(r'\s+', ' ', m_mod.group(1)).strip()}"
        m_c = re.search(r"\b(\d{1,2})[-\s]*core\s*CPU\b", txt, re.I)
        m_pe = re.search(r"\((\d{1,2})\s*performance\s*(?:and|\+|,)\s*(\d{1,2})\s*efficiency\)", txt, re.I)
        m_g = re.search(r"\b(\d{1,2})[-\s]*core\s*GPU\b", txt, re.I)
        m_bw = re.search(r"(\d{2,3}(?:\.\d+)?)\s*GB/s", txt, re.I)
        m_clk = re.search(r"(\d+\.\d+)\s*GHz", txt, re.I)
        m_proc = re.search(r"\b([2345]\s*nm)\b", txt, re.I)
        p_c, e_c = (int(m_pe.group(1)), int(m_pe.group(2))) if m_pe else (None, None)
        it = build_apple_cpu(
            nm, int(m_c.group(1)) if m_c else None, int(m_g.group(1)) if m_g else None,
            m_bw.group(1) if m_bw else None, txt, m_proc.group(1) if m_proc else None,
            f"{m_clk.group(1)} GHz" if m_clk else None, p_c, e_c
        )
        merge_item(store, norm_key(nm), it, source="Wikipedia")

def run():
    cpu_store, gh, wp = {}, "https://githubusercontent.com", "en.wikipedia.org"
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/apple-cpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv", "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                k, item = parse_apple_csv_row(r)
                if k:
                    merge_item(cpu_store, k, item, source="GitHub")
        except Exception:
            pass
    pages = {"List of Apple silicon processors"}
    try:
        s_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": "\"Apple silicon\" processor cores", "srlimit": 12, "format": "json"}))
        for hit in json.loads(fetch_text(s_url, timeout=15)).get("query", {}).get("search", []):
            pages.add(hit["title"])
    except Exception:
        pass
    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json"}))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_apple_wt_dynamic(wt, cpu_store)
        except Exception:
            pass
    with open("cache_apple.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": list(cpu_store.values()), "gpu": []}, f, ensure_ascii=False, indent=2)
    print(f"cache_apple.json SCHEMA_58 動態合成完成: CPU {len(cpu_store)} 筆")

if __name__ == "__main__":
    run()
# ==================== [2/2] fetch_apple.py 結束 ====================


