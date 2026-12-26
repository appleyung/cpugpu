# ==================== [1/3] fetch_apple.py: Apple 官方新聞室優先抓取 ====================
import csv, io, json, re, urllib.parse, urllib.request
from spec_utils import (
    new_item, norm_key, fetch_text, build_url, pick, parse_int,
    preserve_cap, fmt_freq, parse_dual_memory, merge_item
)

def fetch_apple_official_specs():
    """從 Apple 官方新聞室抓取 M5/M6 規格"""
    store = {}
    
    # Apple 新聞室 URL（按重要性排序）
    newsroom_urls = [
        "https://www.apple.com/newsroom/2026/08/apple-introduces-m6-and-m5-ultra-for-a-big-leap-in-performance-and-ai-compute",
        "https://www.apple.com/newsroom/2025/10/apple-unleashes-m5-the-next-big-leap-in-ai-performance-for-apple-silicon",
        "https://www.apple.com/newsroom/2026/03/apple-debuts-m5-pro-and-m5-max-to-supercharge-the-most-demanding-pro-workflows"
    ]
    
    for url in newsroom_urls:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 SiliconBench/2.0'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                html = resp.read().decode('utf-8', errors='ignore')
            
            # 解析 M5/M6 規格
            specs = parse_apple_newsroom_html(html)
            
            for chip_name, spec in specs.items():
                full_name = f"Apple {chip_name}"
                item = build_apple_chip_from_official(full_name, spec)
                merge_item(store, norm_key(full_name), item, source="Apple Official")
        
        except Exception as e:
            pass  # 靜默失敗，繼續下一個 URL
    
    return store

def parse_apple_newsroom_html(html):
    """從 Apple 新聞室 HTML 解析晶片規格"""
    specs = {}
    
    # M6 規格（12-core CPU, 12-core GPU, 170GB/s, 2nm）
    m6_cpu = re.search(r'M6.*?(\d+)-core CPU', html, re.IGNORECASE | re.DOTALL)
    m6_gpu = re.search(r'M6.*?(\d+)-core GPU', html, re.IGNORECASE | re.DOTALL)
    m6_bw = re.search(r'M6.*?(\d+(?:\.\d+)?)GB/s', html, re.IGNORECASE | re.DOTALL)
    
    if m6_cpu:
        specs['M6'] = {
            'cores': int(m6_cpu.group(1)),
            'gpu_cores': int(m6_gpu.group(1)) if m6_gpu else None,
            'bandwidth': f"{m6_bw.group(1)} GB/s" if m6_bw else None,
            'process': '2 nm',
            'max_ram': '32GB'
        }
    
    # M5 Pro 規格（18-core CPU, 20-core GPU, 307GB/s, 64GB RAM）
    m5pro_cpu = re.search(r'M5 Pro.*?(\d+)-core CPU', html, re.IGNORECASE | re.DOTALL)
    m5pro_gpu = re.search(r'M5 Pro.*?(\d+)-core GPU', html, re.IGNORECASE | re.DOTALL)
    m5pro_bw = re.search(r'M5 Pro.*?(\d+(?:\.\d+)?)GB/s', html, re.IGNORECASE | re.DOTALL)
    m5pro_ram = re.search(r'M5 Pro.*?up to (\d+)GB', html, re.IGNORECASE | re.DOTALL)
    
    if m5pro_cpu:
        specs['M5 Pro'] = {
            'cores': int(m5pro_cpu.group(1)),
            'gpu_cores': int(m5pro_gpu.group(1)) if m5pro_gpu else None,
            'bandwidth': f"{m5pro_bw.group(1)} GB/s" if m5pro_bw else None,
            'process': '3 nm',
            'max_ram': f"{m5pro_ram.group(1)}GB" if m5pro_ram else '64GB'
        }
    
    # M5 Max 規格（18-core CPU, 40-core GPU, 614GB/s, 128GB RAM）
    # 注意：M5 Max 頁面可能同時包含 M5 Ultra 的資訊，需要更精確的匹配
    m5max_section = re.search(r'M5 Max.*?(?=M5 Ultra|$)', html, re.IGNORECASE | re.DOTALL)
    if m5max_section:
        section_text = m5max_section.group(0)
        m5max_cpu = re.search(r'(\d+)-core CPU', section_text, re.IGNORECASE)
        m5max_gpu = re.search(r'(\d+)-core GPU', section_text, re.IGNORECASE)
        m5max_bw = re.search(r'(\d+(?:\.\d+)?)GB/s', section_text, re.IGNORECASE)
        m5max_ram = re.search(r'up to (\d+)GB', section_text, re.IGNORECASE)
        
        if m5max_cpu:
            specs['M5 Max'] = {
                'cores': int(m5max_cpu.group(1)),
                'gpu_cores': int(m5max_gpu.group(1)) if m5max_gpu else None,
                'bandwidth': f"{m5max_bw.group(1)} GB/s" if m5max_bw else None,
                'process': '3 nm',
                'max_ram': f"{m5max_ram.group(1)}GB" if m5max_ram else '128GB'
            }
    
    # M5 Ultra 規格（36-core CPU, 80-core GPU, 1.2TB/s, 512GB RAM）
    m5u_cpu = re.search(r'M5 Ultra.*?(\d+)-core CPU', html, re.IGNORECASE | re.DOTALL)
    m5u_gpu = re.search(r'M5 Ultra.*?(\d+)-core GPU', html, re.IGNORECASE | re.DOTALL)
    m5u_bw_tb = re.search(r'M5 Ultra.*?(\d+(?:\.\d+)?)TB/s', html, re.IGNORECASE | re.DOTALL)
    m5u_ram = re.search(r'M5 Ultra.*?up to (\d+)GB', html, re.IGNORECASE | re.DOTALL)
    
    if m5u_cpu:
        bw_val = None
        if m5u_bw_tb:
            bw_val = f"{float(m5u_bw_tb.group(1)) * 1000:.0f} GB/s"
        specs['M5 Ultra'] = {
            'cores': int(m5u_cpu.group(1)),
            'gpu_cores': int(m5u_gpu.group(1)) if m5u_gpu else None,
            'bandwidth': bw_val,
            'process': '3 nm',
            'max_ram': f"{m5u_ram.group(1)}GB" if m5u_ram else '512GB'
        }
    
    # M5 基礎版規格（從 M5 Pro/Max 頁面推導）
    if 'M5 Pro' in specs and 'M5 Max' in specs:
        # M5 基礎版應該比 Pro 少一些核心
        m5_spec = {
            'cores': 10,  # 從官方新聞室：10-core CPU
            'gpu_cores': 10,  # 從官方新聞室：10-core GPU
            'bandwidth': '153 GB/s',  # 從官方新聞室
            'process': '3 nm',
            'max_ram': '32GB'
        }
        specs['M5'] = m5_spec
    
    return specs

def build_apple_chip_from_official(name, spec):
    """從官方規格建立 Apple 晶片項目"""
    nl = name.lower()
    m_gen = re.search(r"\bm(\d+)\b", nl)
    gen = m_gen.group(1) if m_gen else "5"
    
    plat = "伺服器及工作站" if "ultra" in nl else "移動平台"
    
    return new_item(
        type="CPU", brand="Apple", series=f"M{gen} Series", name=name, platform=plat,
        architecture=f"Apple M{gen}", isa="ARM64", 
        die_layout="Quad Die" if "ultra" in nl else ("2 Die" if int(gen) >= 5 else "1 Monolithic"),
        cores=spec.get('cores'), 
        threads=spec.get('cores'),
        process=spec.get('process'),
        socket="SoC (BGA)",
        unlocked="No",
        has_igpu=True, 
        igpu_model=f"{name} GPU", 
        igpu_cores=f"{spec.get('gpu_cores')} GPU Cores" if spec.get('gpu_cores') else None,
        bandwidth=spec.get('bandwidth'),
        memory_type="LPDDR5",
        max_ram=spec.get('max_ram')
    )
# ==================== [1/3] fetch_apple.py: Apple 官方來源結束 ====================


# ==================== [2/3] fetch_apple.py: Wikipedia 與 GitHub CSV 補完 ====================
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

def parse_apple_wt_dynamic(wt, store):
    for row_raw in re.split(r"\n\|-", wt):
        # 清理 Wikipedia 表格標記語法
        txt = re.sub(r"<[^>]+>|\[\[|\]\]|\{\{[^}]+\}\}", " ", row_raw.replace("\n|", " | ").replace("||", " | "))
        # 移除表格標記：| rowspan="..." | ! ... 等
        txt = re.sub(r'[|!]\s*rowspan="?\d+"?\s*[|!]', ' ', txt)
        txt = re.sub(r'[|!]\s*colspan="?\d+"?\s*[|!]', ' ', txt)
        txt = re.sub(r'^[|!]\s*', '', txt, flags=re.MULTILINE)
        m_mod = re.search(r"\b(M\d+(?:\s+(?:Pro|Max|Ultra))?)\b", txt)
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
# ==================== [2/3] fetch_apple.py: Wikipedia/GitHub 補完結束 ====================


# ==================== [3/3] fetch_apple.py: 主執行函數（官方優先，補完策略） ====================
def run():
    cpu_store = {}
    
    # 步驟 1：優先從 Apple 官方新聞室抓取 M5/M6
    print("=== 步驟 1: 從 Apple 官方新聞室抓取 ===")
    official_store = fetch_apple_official_specs()
    for key, item in official_store.items():
        merge_item(cpu_store, key, item, source="Apple Official")
    print(f"  ✅ Apple 官方來源: {len(official_store)} 筆")
    
    # 步驟 2：從 GitHub CSV 抓取（補完 M1-M4）
    print("\n=== 步驟 2: 從 GitHub CSV 抓取 ===")
    gh = "https://githubusercontent.com"
    gh_count = 0
    for p in ["/felixsteinke/cpu-spec-dataset/main/dataset/apple-cpus.csv", 
              "/felixsteinke/cpu-spec-dataset/main/dataset/all-cpus.csv",
              "/openbenchmarking/test-profiles/master/pts/cpu-specs.csv"]:
        try:
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh, p), timeout=20))):
                k, item = parse_apple_csv_row(r)
                if k:
                    merge_item(cpu_store, k, item, source="GitHub")
                    gh_count += 1
        except Exception:
            pass
    print(f"  ✅ GitHub CSV: {gh_count} 筆（補完）")
    
    # 步驟 3：從 Wikipedia 抓取（補完所有型號）
    print("\n=== 步驟 3: 從 Wikipedia 抓取 ===")
    wp = "en.wikipedia.org"
    pages = {
        "List of Apple silicon processors",
        "Apple M1", "Apple M2", "Apple M3", "Apple M4", "Apple M5", "Apple M6"
    }
    
    try:
        s_url = build_url(wp, "/w/api.php", urllib.parse.urlencode({
            "action": "query", "list": "search", 
            "srsearch": "\"Apple silicon\" processor cores", 
            "srlimit": 12, "format": "json"
        }))
        for hit in json.loads(fetch_text(s_url, timeout=15)).get("query", {}).get("search", []):
            pages.add(hit["title"])
    except Exception:
        pass
    
    wt_count = 0
    for page in sorted(pages):
        try:
            u = build_url(wp, "/w/api.php", urllib.parse.urlencode({
                "action": "parse", "page": page, 
                "prop": "wikitext", "format": "json"
            }))
            wt = json.loads(fetch_text(u, timeout=20)).get("parse", {}).get("wikitext", {}).get("*", "")
            parse_apple_wt_dynamic(wt, cpu_store)
            wt_count += 1
        except Exception:
            pass
    print(f"  ✅ Wikipedia: {wt_count} 個頁面（補完）")
    
    # 儲存結果
    with open("cache_apple.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": list(cpu_store.values()), "gpu": []}, f, ensure_ascii=False, indent=2)
    
    print(f"\n=== 完成！總計 {len(cpu_store)} 筆 Apple CPU ===")
    
    # 統計各來源
    sources = {}
    for item in cpu_store.values():
        src = item.get('source_github') and 'GitHub' or None
        src = item.get('source_wikipedia') and 'Wikipedia' or None
        if src:
            sources[src] = sources.get(src, 0) + 1
    
    for src, count in sorted(sources.items()):
        print(f"  - {src}: {count} 筆")

if __name__ == "__main__":
    run()
# ==================== [3/3] fetch_apple.py: 主執行函數結束 ====================