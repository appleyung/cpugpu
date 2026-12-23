# SiliconBench Pro v3.8.3 專案交接文件

## 📋 專案概述

SiliconBench Pro 是一個硬體規格比較平台，专注于 CPU、GPU 和 AI 基準測試資料的動態抓取與視覺化比較。

**版本**: v3.8.3  
**狀態**: 🟢 PRODUCTION READY & FULLY DOCUMENTED  
**交接時間**: 2026-12-23 12:14:19

---

## 📊 資料統計

- **data.json 筆數**: 3,129 筆
- **欄位數量**: 39 個（包含 ai_sources）
- **ai_sources 欄位**: ✅ 已存在

### 品牌統計
- **AMD**: 2,156 筆
- **Intel**: 949 筆
- **Apple**: 22 筆
- **NVIDIA**: 2 筆

---

## 🔒 核心鐵則（必須嚴格遵守）

### 1. 零寫死（Zero-Hardcode）
- 前端 app.js 嚴禁包含任何硬編碼的型號、插槽或規格推測對照表
- 100% 純粹讀取後端產出的 data.json
- 所有硬體規格、跑分與 AI 基準速度皆透過 Python 腳本從網路動態抓取並解析

### 2. 推算數據加括號標示
- 凡是系統依公式或插槽推算的數值，必須加上括號 (...)
- 只有網上實測／官方數據才不加括號
- 範例：(541)、(1866 MT/s)、(29.9 GB/s)、(24.2) t/s

### 3. 程式碼輸出格式規範
- 每個獨立分段必須嚴格控制在 ≤ 45 行以內
- 每段開頭與結尾必須附上雙向區塊分隔註解
- 範例：`# ======== [1/2] ... ========` 或 `// ==================== [1/5] ... ====================`

### 4. 動態抓取
- 所有硬體規格、跑分與 AI 基準速度皆透過 Python 腳本從網路動態抓取
- 嚴禁在程式碼中寫死型號速度字典
- 平台分類一律由 `spec_utils.classify_platform` 依網路抓到的原始語意動態判定

---

## 📐 SCHEMA_38 資料結構（39 個欄位）

### 基本資訊（5 個）
- `type`: CPU/GPU
- `brand`: AMD/Intel/NVIDIA/Apple
- `series`: 系列名稱
- `name`: 完整型號名稱
- `source`: 資料來源（GitHub/Wikipedia/PassMark）

### 架構資訊（3 個）
- `architecture`: 微架構名稱
- `isa`: 指令集架構（x86-64/ARM64/x86-32）
- `codename`: 研發代號

### 核心規格（4 個）
- `cores`: 核心數
- `threads`: 執行緒數
- `boost_clock`: 最高時脈
- `base_clock`: 基礎時脈

### 快取層級（3 個）
- `l1_cache`: L1 快取
- `l2_cache`: L2 快取
- `l3_cache`: L3 快取

### 功耗規格（4 個）
- `tdp`: 熱設計功耗
- `process`: 製程工藝
- `socket`: 插槽類型
- `tjmax`: 最高操作溫度

### 介面規格（5 個）
- `pcie`: PCIe 版本
- `vram`: 顯存容量
- `max_ram`: 最大支援 RAM
- `bus_width`: 匯流排位寬
- `memory_type`: 記憶體類型

### 記憶體規格（2 個）
- `max_memory_speed`: 記憶體速率
- `bandwidth`: 記憶體頻寬

### 內顯資訊（4 個）
- `has_igpu`: 是否有內顯
- `igpu_model`: 內顯型號
- `igpu_cores`: 內顯核心數
- `igpu_clock`: 內顯時脈

### 平台分類（2 個）
- `module`: 模組/封裝
- `platform`: 平台分類（個人電腦/移動平台/伺服器及工作站）

### 跑分資料（2 個）
- `cpu_score`: PassMark CPU 分數
- `gpu_score`: PassMark GPU 分數

### AI 基準（5 個）
- `ai_q4_8b`: Q3.5 9B (Qwen3.5-9B)
- `ai_q4_14b`: G4 12B (Gemma-4-12B)
- `ai_q4_32b`: G4 26BA4B (Gemma-4-26B-A4B，MoE 稀疏激活)
- `ai_q4_70b`: Q4 35BA3B (Qwen4-35B-A3B，MoE 稀疏激活)
- `ai_sources`: AI 基準測試來源（v3.8.3 新增）

---

## 🎨 卡片結構

### 第一區：卡片頂部 (card-top)
- **第一行**: `[type] [brand] [series]`
- **第二行**: `[source1] [source2] [platform]`
- **第三行**: `[name]`（型號標題）

### 第二區：指標盒 (metrics-box) - 三部分
- **左側**: 核心數與時脈（兩行顯示）
  - 第一行: `[cores] / [threads]`
  - 第二行: `[base_clock] / [boost_clock]`
  - 內顯資訊
- **中間**: 快取層級（向左移 8px）
  - L1: `[l1_cache]`
  - L2: `[l2_cache]`
  - L3: `[l3_cache]`
- **右側**: PassMark 基準跑分
  - CPU: `[cpu_score]`
  - GPU: `[gpu_score]`
  - 進度條視覺化

### 第三區：標籤區 (meta-tags)
- `architecture`, `isa`, `codename`, `module`, `socket`
- `pcie`, `memory_type`, `max_memory_speed`
- `bandwidth`, `tdp`, `process`, `tjmax`

### 第四區：AI 基準測試區 (ai-strip)
- Q3.5 9B: `[ai_q4_8b]`
- G4 12B: `[ai_q4_14b]`
- G4 26BA4B: `[ai_q4_32b]`
- Q4 35BA3B: `[ai_q4_70b]`

---

## 🤖 AI 基準測試來源（8 個）

1. **lifeidle/Qwen4-35B-A3B-Benchmarks**
2. **BAEM1N/llm-bench**
3. **Incept5/gemma4-benchmark**
4. **kr4ckhe4d/local-llm-benchmarks**
5. **Local LLM Coding Harder Test**
6. **heilcheng/openevals**
7. **LocalMaxxing**
8. **mbijon Consolidated LLM Benchmarks**

---

## 📁 檔案結構

### 核心程式碼檔案
- `app.js` (291 行) - 前端邏輯與卡片渲染
- `index.html` (123 行) - 頁面結構與樣式
- `spec_utils.py` (92 行) - SCHEMA_38 定義與共用工具
- `run_all.py` (24 行) - 建庫腳本總控
- `merge_and_build.py` (226 行) - 資料合併與建庫
- `fetch_ai_benchmarks.py` (139 行) - AI 基準測試抓取

### 資料抓取模組
- `fetch_apple.py` - Apple Silicon 資料抓取
- `fetch_cpu_amd.py` - AMD CPU 資料抓取
- `fetch_cpu_intel.py` - Intel CPU 資料抓取
- `fetch_cpu_nvidia.py` - NVIDIA CPU 資料抓取
- `fetch_gpu_amd.py` - AMD GPU 資料抓取
- `fetch_gpu_nvidia.py` - NVIDIA GPU 資料抓取
- `fetch_gpu_intel.py` - Intel GPU 資料抓取
- `fetch_passmark.py` - PassMark 跑分抓取

### 資料檔案
- `data.json` (3.2 MB) - 最終資料檔（3,129 筆）
- `data.csv` - CSV 格式輸出
- `data.js` - JSONP 格式（供本機開啟）

### 快取檔案
- `cache_apple.json`
- `cache_cpu_amd.json`
- `cache_cpu_intel.json`
- `cache_cpu_nvidia.json`
- `cache_gpu_amd.json`
- `cache_gpu_intel.json`
- `cache_passmark.json`
- `.cache/ai_benchmarks.json`

### 文件檔案
- `.log/SYSTEM_PROMPT_FOR_NEXT_AI.txt` - 系統提示字（主文件）
- `.log/PROJECT_HANDOVER_v3.8.3_COMPLETE.md` - 完整交接文件
- `.log/HANDOVER_COMPLETE.txt` - 交接完成確認
- `.log/CHANGELOG_ai_sources_fix.md` - ai_sources 修正記錄

---

## 🔄 run_all.py 執行順序

1. `fetch_apple.py`
2. `fetch_cpu_amd.py`
3. `fetch_cpu_nvidia.py`
4. `fetch_cpu_intel.py`
5. `fetch_gpu_amd.py`
6. `fetch_gpu_nvidia.py`
7. `fetch_gpu_intel.py`
8. `fetch_passmark.py`
9. `fetch_ai_benchmarks.py`（v3.8.3 新增）
10. `merge_and_build.py`

---

## 💡 開發建議

### 修改前端時
- 確保不違反零寫死原則
- 所有推算數據必須加括號
- 程式碼分段不超過 45 行

### 新增欄位時
1. 更新 `spec_utils.py` 的 SCHEMA_38
2. 更新所有 `fetch_*.py` 腳本
3. 更新 `merge_and_build.py`
4. 更新 `app.js` 的卡片渲染

### 新增 AI 基準測試來源
- 修改 `fetch_ai_benchmarks.py` 的 `AI_SOURCES` 字典

### 修改卡片結構
- 修改 `app.js` 的 `cardHTML()` 函數

---

## ❓ 常見問題

### Q: 如何新增 AI 基準測試來源？
A: 修改 `fetch_ai_benchmarks.py` 的 `AI_SOURCES` 字典

### Q: 如何修改卡片結構？
A: 修改 `app.js` 的 `cardHTML()` 函數

### Q: 如何新增欄位？
A: 
1. 更新 `spec_utils.py` 的 SCHEMA_38
2. 更新所有 `fetch_*.py` 腳本
3. 更新 `merge_and_build.py`
4. 更新 `app.js` 的卡片渲染

### Q: 如何重建資料？
A: 執行 `python run_all.py`

---

## ✅ 交接確認清單

- [x] 所有核心檔案已驗證
- [x] data.json 結構正確（39 個欄位）
- [x] ai_sources 欄位存在
- [x] 卡片結構已優化
- [x] 文件齊全
- [x] 核心鐵則已記錄
- [x] SCHEMA_38 定義完整
- [x] AI 基準測試來源已列出
- [x] 檔案索引已建立

---

## 🎯 專案狀態

**🟢 PRODUCTION READY & FULLY DOCUMENTED**

- ✅ data.json: 3,129 筆資料
- ✅ 欄位數量: 39 個
- ✅ ai_sources: 已存在
- ✅ 所有核心功能: 正常運作
- ✅ 文件齊全: 完整交接

---

## 📝 版本歷史

### v3.8.3 (當前版本)
