# ======== [1/3] AI 基準測試庫動態抓取引擎 (8大公開來源) ========
import re, json, os, urllib.request
from spec_utils import fetch_text, norm_key

AI_SOURCES = {
    "lifeidle_qwen4": {"url": "https://github.com/lifeidle/Qwen4-35B-A3B-Benchmarks", "model": "Qwen4-35B-A3B"},
    "baem1n_llm_bench": {"url": "https://github.com/BAEM1N/llm-bench", "model": "Qwen3.5-9B"},
    "incept5_gemma4": {"url": "https://github.com/Incept5/gemma4-benchmark", "model": "Gemma-4-26B-A4B"},
    "kr4ckhe4d_local": {"url": "https://github.com/kr4ckhe4d/local-llm-benchmarks", "model": "multi"},
    "local_llm_coding": {"url": "https://github.io", "model": "Qwen3.5-9B,Gemma-4-26B-A4B"},
    "heilcheng_openevals": {"url": "https://github.com/heilcheng/openevals", "model": "Gemma-4-12B,Qwen3.5"},
    "localmaxxing": {"url": "https://localmaxxing.com", "model": "Qwen4-35B-A3B"},
    "mbijon_consolidated": {"url": "https://github.com/mbijon", "model": "Gemma4-26BA4B,Qwen3.5"}
}

def fetch_github_readme(repo_url):
    """從 GitHub repo 抓取 README.md 內容"""
    try:
        parts = repo_url.rstrip("/").split("/")
        if len(parts) < 2: return ""
        owner, repo = parts[-2], parts[-1]
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/main/README.md"
        return fetch_text(raw_url, timeout=15)
    except Exception as e:
        print(f"⚠️ 無法讀取 {repo_url}: {e}")
        return ""

def parse_token_speed_table(text):
    """從 Markdown 表格或文字中解析 token/s 數據"""
    results = []
    # 匹配常見模式: "GPU Name ... XX.X t/s" 或 "XX tokens/sec"
    patterns = [
        r"([A-Z][a-zA-Z0-9\s\-]+(?:RX|RTX|GTX|Radeon|GeForce)[^\n]{0,60}?)\s*[:\-–]\s*(\d+(?:\.\d+)?)\s*(?:t/s|tokens?/s|tok/s)",
        r"([A-Z][a-zA-Z0-9\s\-]+(?:RX|RTX|GTX|Radeon|GeForce)[^\n]{0,60}?)\s*\|\s*(\d+(?:\.\d+)?)\s*(?:t/s|tokens?/s)",
        r"(\d+(?:\.\d+)?)\s*(?:t/s|tokens?/s).*?([A-Z][a-zA-Z0-9\s\-]+(?:RX|RTX|GTX|Radeon|GeForce))"
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, re.I | re.M):
            if len(m.groups()) >= 2:
                hw_raw, tps_str = m.group(1), m.group(2)
                try:
                    tps = float(tps_str)
                    if 0.5 <= tps <= 800.0:  # 合理範圍過濾
                        results.append({"hardware": hw_raw.strip(), "tps": tps})
                except ValueError:
                    pass
    return results

def fetch_localmaxxing():
    """抓取 LocalMaxxing 網站的基準測試資料"""
    try:
        html = fetch_text("https://localmaxxing.com", timeout=20)
        # 尋找包含 GPU 型號與 t/s 的區塊
        results = []
        # 常見模式: "RX 9070 XT ... 45.2 t/s"
        for m in re.finditer(r"([A-Z][a-zA-Z0-9\s\-]+(?:RX|RTX|GTX)[^<\n]{0,80}?)\s*[:\-–]\s*(\d+(?:\.\d+)?)\s*t/s", html, re.I):
            hw, tps = m.group(1).strip(), float(m.group(2))
            if 0.5 <= tps <= 800.0:
                results.append({"hardware": hw, "tps": tps})
        return results
    except Exception as e:
        print(f"⚠️ LocalMaxxing 抓取失敗: {e}")
        return []

# ======== [1/3] AI 基準測試抓取引擎結束 ========


# ======== [2/3] GitHub Repo README 批次抓取與模型對應解析 ========
def fetch_all_github_repos():
    """批次抓取所有 GitHub repo 的 README 並解析 token/s"""
    all_results = {}
    for src_id, info in AI_SOURCES.items():
        if "github.com" not in info["url"]: continue
        print(f"📡 正在抓取 {src_id}...", flush=True)
        readme = fetch_github_readme(info["url"])
        if not readme: continue
        
        # 解析表格與文字中的 token/s
        parsed = parse_token_speed_table(readme)
        if parsed:
            all_results[src_id] = parsed
            print(f"  ✓ {src_id}: 找到 {len(parsed)} 筆數據")
        else:
            print(f"  ⚠️ {src_id}: 未找到 token/s 數據")
    return all_results

def normalize_hardware_name(hw_raw):
    """標準化硬體名稱以便與 store 匹配"""
    # 移除常見後綴與品牌前綴
    s = str(hw_raw).strip()
    s = re.sub(r"\s*\(.*?\)", "", s)  # 移除括號內容
    s = re.sub(r"\s+with\s+.*$", "", s, flags=re.I)  # 移除 "with ..."
    s = re.sub(r"\b(?:16GB|8GB|24GB|32GB|48GB)\b", "", s, flags=re.I)  # 移除容量標記
    s = re.sub(r"\s+", " ", s).strip()
    return norm_key(s)

def map_model_to_slot(model_name):
    """將模型名稱對應到 SCHEMA_38 的 AI 欄位"""
    m = str(model_name).lower()
    if any(x in m for x in ["9b", "qwen3.5-9b"]): return "ai_q4_8b"
    if any(x in m for x in ["12b", "gemma-4-12b"]): return "ai_q4_14b"
    if any(x in m for x in ["26b", "a4b", "gemma-4-26b"]): return "ai_q4_32b"
    if any(x in m for x in ["35b", "a3b", "qwen4-35b"]): return "ai_q4_70b"
    return None

# ======== [2/3] GitHub 抓取結束 ========


# ======== [3/3] 主執行流程、資料合併與 JSON 快取輸出 ========
def build_ai_benchmarks_cache():
    """建立 AI 基準測試快取檔案"""
    print("=== 開始抓取 AI 基準測試資料 ===", flush=True)
    
    # 1. 抓取所有 GitHub repo
    github_data = fetch_all_github_repos()
    
    # 2. 抓取 LocalMaxxing
    localmaxxing_data = fetch_localmaxxing()
    if localmaxxing_data:
        github_data["localmaxxing"] = localmaxxing_data
        print(f"  ✓ localmaxxing: 找到 {len(localmaxxing_data)} 筆數據")
    
    # 3. 組建快取結構
    cache = {
        "sources": list(AI_SOURCES.keys()),
        "data": {}
    }
    
    for src_id, entries in github_data.items():
        cache["data"][src_id] = []
        for entry in entries:
            hw_key = normalize_hardware_name(entry["hardware"])
            if not hw_key: continue
            
            # 嘗試對應模型欄位（如果原始資料有標註模型）
            slot = None  # 大部分情況無法從硬體名稱推斷模型，需留給 merge_and_build.py 處理
            
            cache["data"][src_id].append({
                "hardware_raw": entry["hardware"],
                "hardware_key": hw_key,
                "tps": entry.get("tps"),
                "model_slot": slot
            })
    
    # 4. 寫入快取檔案
    os.makedirs(".cache", exist_ok=True)
    cache_path = ".cache/ai_benchmarks.json"
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    
    print(f"✓ AI 基準測試快取已儲存至 {cache_path}")
    return cache

if __name__ == "__main__":
    build_ai_benchmarks_cache()