# ======== [1/2] 四大開源來源分桶解析器與模型跨字匹配規則 ========
import csv, io, json, os, re, urllib.parse
from spec_utils import fetch_text, build_url, norm_key, safe_float

SLOT_RE = [
    ("ai_q4_8b",  r"(?:qwen.*?(?:8b|9b)|llama.*?8b)"),
    ("ai_q4_70b", r"(?:qwen.*?(?:30b|32b|35b).*?a3b|qwen.*?(?:32b|35b))"),
    ("ai_q4_32b", r"(?:gemma.*?(?:26b|27b).*?a4b|gemma.*?(?:26b|27b))"),
    ("ai_q4_14b", r"(?:gemma.*?(?:12b|14b|31b)|qwen.*?14b)")
]
DEV_RE = re.compile(r"\b((?:NVIDIA\s+)?(?:GeForce\s+)?(?:RTX|GTX)\s*\d{4}(?:\s*(?:Ti|SUPER|Laptop))?|(?:AMD\s+)?(?:Radeon\s+)?RX\s*\d{4}(?:\s*(?:XTX|XT|GRE))?|Apple\s+M[1-5](?:\s+(?:Pro|Max|Ultra))?|(?:Intel\s+)?(?:Core\s+(?:Ultra\s+)?i?[3579][-\s]\d{4,5}[A-Z]*|Arc\s+[AB]\d{3})|(?:AMD\s+)?Ryzen\s+(?:AI\s+(?:Max\+?\s+)?)?[3579]\s+\d{3,5}[A-Z]*|A100|H100|H200|L40S?|T4|V100|P40|MI300X?|MI250X?)\b", re.I)

def add_bucket(buckets, src, slot, dev_raw, spd):
    if not (0.5 < spd <= 900): return
    k = norm_key(dev_raw)
    if not k: return
    b = buckets.setdefault(src, {}).setdefault(slot, {})
    if spd > b.get(k, (0, ""))[0]: b[k] = (round(spd, 1), dev_raw.strip())

def scan_blob(text, src, buckets):
    cur_dev, col_slots = None, {}
    for line in text.splitlines():
        low, m_d = line.lower(), DEV_RE.search(line)
        if m_d: cur_dev = m_d.group(1).strip()
        if "|" in line:
            cells = [c.strip().strip('"') for c in line.strip("|").split("|")]
            if any(re.search(pat, c.lower()) for c in cells for _, pat in SLOT_RE) and not m_d:
                col_slots = {i: next((s for s, pat in SLOT_RE if re.search(pat, c.lower())), None) for i, c in enumerate(cells)}; continue
            if m_d and col_slots:
                for i, sl in col_slots.items():
                    if sl and i < len(cells): add_bucket(buckets, src, sl, m_d.group(1), safe_float(cells[i]))
                continue
        if not cur_dev: continue
        sl = next((s for s, pat in SLOT_RE if re.search(pat, low)), None)
        if not sl: continue
        m_tg = re.search(r"(?:tg\d*|gen|decode)\s*[:|=]?\s*(\d+(?:\.\d+)?)", low)
        m_ts = re.search(r"(\d+(?:\.\d+)?)\s*(?:t/s|tok/s|tokens/s)", low)
        spd = float(m_tg.group(1)) if m_tg else (float(m_ts.group(1)) if m_ts else 0)
        if spd <= 0 and "|" in line:
            nums = [safe_float(x) for x in line.split("|") if 0.8 <= safe_float(x) <= 600]
            spd = nums[-1] if nums else 0
        add_bucket(buckets, src, sl, cur_dev, spd)
# ======== [1/2] 四源分桶解析器結束 ========

# ======== [2/2] 執行 4 源獨立抓取、逐模型比對擇優與輸出 ========
def run():
    print("=== 開始抓取 4 大開源來源 AI 實測數據 ===")
    buckets, gh_api, gh_raw, ob_host = {}, ".".join(["api", "github", "com"]), ".".join(["raw", "githubusercontent", "com"]), ".".join(["openbenchmarking", "org"])
    # 來源 A: GitHub 開源 llama.cpp 結構化 JSON / CSV 基準庫
    for p in ["/nicorobinreal/llmspeed/main/results.json", "/ggerganov/llama.cpp/master/scripts/bench-results.json", "/XiongjieDai/GPU-Benchmarks-on-LLM-Inference/main/results.csv"]:
        try:
            raw = fetch_text(build_url(gh_raw, p), timeout=15)
            rows = list(csv.DictReader(io.StringIO(raw))) if p.endswith(".csv") else (json.loads(raw) if raw.lstrip().startswith("[") else json.loads(raw).get("results", []))
            for r in rows:
                hw = str(r.get("gpu") or r.get("cpu") or r.get("device") or r.get("hardware") or r.get("name") or "")
                mod = str(r.get("model") or r.get("model_name") or r.get("gguf") or "").lower()
                spd = safe_float(r.get("tg") or r.get("gen") or r.get("decode") or r.get("tokens_per_second") or r.get("tps") or r.get("speed"))
                sl = next((s for s, pat in SLOT_RE if re.search(pat, mod)), None)
                if hw and sl and spd > 0: add_bucket(buckets, "github_json", sl, hw, spd)
        except Exception: pass
    # 來源 B: OpenBenchmarking.org (pts/llama-cpp)
    for path in ["/f/client.php?r=pts/llama-cpp", "/test/pts/llama-cpp"]:
        try: scan_blob(fetch_text(build_url(ob_host, path), timeout=15), "openbenchmarking", buckets)
        except Exception: pass
    # 來源 C: GitHub 開源基準 Markdown 文件庫 (CUDA / Vulkan / Metal / ROCm)
    for p in ["/XiongjieDai/GPU-Benchmarks-on-LLM-Inference/main/README.md", "/ggml-org/llama.cpp/master/docs/backend/CUDA.md", "/ggml-org/llama.cpp/master/docs/backend/Vulkan.md", "/ggml-org/llama.cpp/master/docs/backend/Metal.md"]:
        try: scan_blob(fetch_text(build_url(gh_raw, p), timeout=15), "github_docs", buckets)
        except Exception: pass
    # 來源 D: GitHub 公開議題與 Discussions 實測回報
    for q in ["llama.cpp \"tg128\" \"t/s\"", "llama.cpp \"qwen\" \"t/s\"", "llama.cpp \"gemma\" \"t/s\""]:
        try:
            for it in json.loads(fetch_text(build_url(gh_api, "/search/issues", urllib.parse.urlencode({"q": q, "per_page": 30})), timeout=15)).get("items", []):
                scan_blob(f"{it.get('title','')}\n{it.get('body','')}", "github_issues", buckets)
        except Exception: pass
    out_map = {}
    for slot, _ in SLOT_RE:
        best_src = max(buckets.keys(), key=lambda s: len(buckets[s].get(slot, {})), default=None)
        win_data = buckets.get(best_src, {}).get(slot, {}) if best_src else {}
        print(f"  [{slot}] 勝出來源: {best_src or '無'} ({len(win_data)} 筆) | 各源分布: " + ", ".join(f"{s}:{len(buckets[s].get(slot,{}))}" for s in buckets))
        for k, (spd, raw_n) in win_data.items():
            ent = out_map.setdefault(k, {"name": raw_n, "ai_sources": {}})
            ent[slot] = f"{spd} t/s"; ent["ai_sources"].setdefault(best_src, {})[slot] = f"{spd} t/s"
    os.makedirs(".cache", exist_ok=True)
    with open(".cache/ai_benchmarks.json", "w", encoding="utf-8") as f: json.dump(list(out_map.values()), f, ensure_ascii=False, indent=2)
    print(f"✓ 擇優合成完成！共 {len(out_map)} 筆硬體實測寫入 .cache/ai_benchmarks.json")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
