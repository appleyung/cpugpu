# SiliconBench Pro v3.8.3 安裝與使用指南

## 快速開始

### 1. 執行完整建庫流程

```bash
cd "C:/Users/395max/Desktop/Bionic輸出檔/Github/cpugpu"
python run_all.py
```

這將會：
- 抓取所有 CPU/GPU 規格資料（AMD、Intel、NVIDIA、Apple）
- 抓取 PassMark 跑分資料
- **新增**：抓取 8 個 AI 基準測試來源的 token/s 數據
- 合併所有資料並輸出 `data.json` 和 `data.csv`

### 2. 驗證 AI 基準測試抓取

執行後檢查終端機輸出，應該看到類似以下訊息：
```
=== 開始抓取 AI 基準測試資料 ===
📡 正在抓取 lifeidle_qwen4...
  ✓ lifeidle_qwen4: 找到 X 筆數據
📡 正在抓取 baem1n_llm_bench...
  ✓ baem1n_llm_bench: 找到 X 筆數據
...
=== AI 基準測試快取完成！共 X 筆數據，已儲存至 cache_ai_benchmarks.json ===
```

### 3. 開啟網頁前端

#### 方法 A：本地檔案瀏覽器（簡單測試）
直接在檔案總管中雙擊 `index.html`

#### 方法 B：本地 HTTP 伺服器（推薦，避免 CORS 問題）
```bash
# Python 3
python -m http.server 8000

# 或 Python 2
python -m SimpleHTTPServer 8000
```
然後開啟瀏覽器訪問 `http://localhost:8000`

#### 方法 C：部署到 GitHub Pages
1. 將所有檔案推送到 GitHub repo
2. 啟用 GitHub Pages（Settings → Pages → Source: main branch）
3. 訪問 `https://<username>.github.io/<repo-name>/`

## 新功能使用說明

### AI 來源切換器

在篩選列中找到了新的「AI來源」滾輪控件嗎？它位於「架構」滾輪右側。

#### 使用方法：

1. **點擊滾輪**：會彈出毛玻璃浮層，顯示所有可用來源
2. **多選模式**：可以同時選擇多個來源（ORA 邏輯）
3. **篩選效果**：
   - 選擇「全部」：顯示所有硬體（預設行為）
   - 選擇特定來源：只顯示該來源有實測數據的硬體

#### 可用來源清單：

| 來源 ID | 顯示名稱 | 涵蓋模型 |
|---------|----------|----------|
| lifeidle_qwen4 | Qwen4-35B | Qwen4-35B-A3B |
| baem1n_llm_bench | BAEM1N | Qwen3.5-9B |
| incept5_gemma4 | Gemma4 | Gemma-4-26B-A4B |
| kr4ckhe4d_local | Local Bench | 主流 9B–35B 模型 |
| local_llm_coding | Coding Test | Qwen3.5-9B, Gemma-4-26B-A4B |
| heilcheng_openevals | OpenEvals | Gemma-4-12B, Qwen3.5 |
| localmaxxing | LocalMaxxing | Qwen4-35B-A3B |
| mbijon_consolidated | Consolidated | Gemma4-26BA4B, Qwen3.5 |

### AI 指標顯示邏輯

卡片上的 4 個 AI 指標格子（Q3.5 9B、G4 12B、G4 26BA4B、Q4 35BA3B）遵循以下規則：

1. **無來源篩選時**（state.aiSource.size === 0）：
   - 顯示 `d.ai_q4_8b` 等標準欄位的值
   - 如果是公式推算值，會顯示為 `(XX.X) t/s`（有括號）
   - 如果是實測數據，顯示為 `XX.X t/s`（無括號）

2. **有來源篩選時**（state.aiSource.size > 0）：
   - 優先檢查 `d.ai_<source_key>` 欄位是否存在
   - 如果存在且有用戶選擇的來源，顯示該來源的實測數據（無括號）
   - 如果不存在，退回顯示標準欄位的值（可能有括號）

## 疑難排解

### 問題 1：fetch_ai_benchmarks.py 執行失敗

**可能原因**：
- 網路連線問題（無法訪問 GitHub 或 LocalMaxxing）
- GitHub repo 不存在或已改名
- 正則表達式無法匹配新的 HTML/Markdown 格式

**解決方法**：
```bash
# 手動測試抓取功能
python fetch_ai_benchmarks.py

# 檢查快取檔案是否生成
ls -lh cache_ai_benchmarks.json

# 如果失敗，可以跳過此步驟，不影響其他功能
# merge_and_build.py 會優雅地處理缺失的快取檔案
```

### 問題 2：前端看不到「AI來源」滾輪

**檢查清單**：
1. 確認 `index.html` 包含 `<div id="aiSourceDial">`
2. 確認 `app.js` 包含 `new DialWheel(document.getElementById("aiSourceDial"), ...)`
3. 清除瀏覽器快取（Ctrl+F5 或 Cmd+Shift+R）
4. 開啟開發者主控台（F12），檢查是否有 JavaScript 錯誤

### 問題 3：AI 指標顯示不正確

**除錯步驟**：
1. 檢查 `data.json` 中是否有 `ai_lifeidle_qwen4` 等欄位
2. 確認 `cache_ai_benchmarks.json` 內容正確
3. 在瀏覽器主控台中執行：
   ```javascript
   console.log(ALL_DATA[0]);  // 查看第一筆資料結構
   console.log(state.aiSource);  // 查看當前選中的來源
   ```

### 問題 4：清除篩選按鈕計數不正確

**檢查**：
- `app.js` 第 259 行的計數邏輯是否包含 `state.aiSource`
- 確認 `resetAllFilters()` 函數中有 `state.aiSource.clear()`

## 效能優化建議

### 1. 減少抓取頻率

如果频繁執行 `run_all.py` 導致被封鎖，可以修改 `.github/workflows/update.yml` 降低排程頻率：

```yaml
# 從每天改為每週
on:
  schedule:
    - cron: '0 20 * * 0'  # 每週日凌晨 4 點（UTC+8）
```

### 2. 本地快取策略

在 `fetch_ai_benchmarks.py` 中加入快取過期檢查：

```python
import time
CACHE_MAX_AGE = 86400  # 24 小時

def is_cache_valid():
    if not os.path.exists("cache_ai_benchmarks.json"):
        return False
    mtime = os.path.getmtime("cache_ai_benchmarks.json")
    return (time.time() - mtime) < CACHE_MAX_AGE
```

### 3. 並行抓取

使用 `concurrent.futures` 加速多個 GitHub repo 的抓取：

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {executor.submit(fetch_github_readme, url): src_id 
               for src_id, url in AI_SOURCES.items()}
    for future in as_completed(futures):
        # 處理結果...
```

## 進階配置

### 自訂 AI 來源

編輯 `fetch_ai_benchmarks.py` 中的 `AI_SOURCES` 字典：

```python
AI_SOURCES = {
    "my_custom_source": {
        "url": "https://github.com/username/repo",
        "model": "Model-Name"
    },
    # ... 新增更多來源
}
```

然後在 `app.js` 的 `aiSourceDial` 滾輪選項中加入對應項目。

### 調整正則表達式

如果新的 repo 使用不同的格式，修改 `parse_token_speed_table()` 函數中的 `patterns` 列表：

```python
patterns = [
    r"你的新正則表達式",
    # ... 更多模式
]
```

## 技術支援

如有問題，請檢查：
1. `CHANGELOG_v3.8.3.md` - 詳細變更記錄
2. `DEVELOPMENT_SUMMARY_v3.8.3.md` - 開發總結
3. GitHub Issues（如果專案有公開 repo）

---
**版本**：v3.8.3  
**最後更新**：2026-12-22
