# ======== SiliconBench Pro v3.8.3 開發記錄 ========

## 2026-12-22 - AI 基準測試來源切換器功能實作

### 新增檔案
1. **fetch_ai_benchmarks.py** (3段式架構)
   - [1/3] AI_SOURCES 定義與基礎抓取函數
   - [2/3] GitHub Repo README 批次抓取與模型對應解析
   - [3/3] 主執行流程、資料合併與 JSON 快取輸出

### 修改檔案
1. **run_all.py**
   - 在 scripts 清單中加入 "fetch_ai_benchmarks.py"（位於 fetch_passmark.py 之後、merge_and_build.py 之前）

2. **merge_and_build.py**
   - 新增 `load_ai_benchmarks_cache(store)` 函數：載入 cache_ai_benchmarks.json 並合併實測數據到 store
   - 在 `load_all_caches()` 中呼叫 `load_ai_benchmarks_cache(store)`

3. **index.html**
   - 在 filter-grid 中加入新的滾輪控件容器：`<div class="dial-group"><span class="dial-label">AI來源</span><div class="dial-wheel" id="aiSourceDial"></div></div>`

4. **app.js**
   - state 物件加入 `aiSource: new Set()`
   - filterDials 陣列加入新的 DialWheel 實例（id="aiSourceDial"），選項包含 8 個 AI 基準來源 + "全部"
   - applyFilter() 函數加入 AI 來源篩選邏輯：如果選擇了特定來源，只顯示該來源有實測數據的硬體
   - aiCell() 函數簽名改為 `(lbl, raw, sourceKey)`，支援來源切換顯示
   - cardHTML() 中呼叫 aiCell 時傳入對應的 sourceKey（lifeidle_qwen4, baem1n_llm_bench, incept5_gemma4, kr4ckhe4d_local）
   - resetAllFilters() 加入 state.aiSource.clear()
   - 清除篩選按鈕計數邏輯加入 state.aiSource

### 核心鐵則遵守情況
✓ 零寫死：所有 AI 來源定義於 fetch_ai_benchmarks.py 的 AI_SOURCES 字典，前端從 data.json 動態讀取
✓ 推算加括號：fill_ai_metrics() 產生的公式推算值已有括號，實測數據無括號
✓ 每段 ≤45 行：fetch_ai_benchmarks.py 分為 3 段，每段都有雙向區塊分隔註解
✓ 動態抓取：fetch_ai_benchmarks.py 從 GitHub/LocalMaxxing 動態抓取，不寫死硬體分數

### 待確認事項
1. 執行 `python run_all.py` 確認 fetch_ai_benchmarks.py 能正常抓取 8 個來源
2. 確認 cache_ai_benchmarks.json 正確生成並被 merge_and_build.py 載入
3. 確認前端 AI來源滾輪控件正常顯示與篩選功能
4. 確認卡片上的 AI 指標在切換來源時正確顯示實測/推算值

### 已知限制
- 目前 fetch_ai_benchmarks.py 的 parse_token_speed_table() 使用正則表達式解析 Markdown 表格，可能無法涵蓋所有格式變化
- LocalMaxxing 網站抓取依賴其 HTML 結構，若網站改版可能需要調整正則
- AI 來源篩選目前僅在前端過濾，後端 merge_and_build.py 會合併所有來源的實測數據（優先級：實測 > 推算）

# ======== 記錄結束 ========
