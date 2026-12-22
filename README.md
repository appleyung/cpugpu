
## v3.8.3 新功能 (2026-12-22)

### AI 基準測試來源切換器

本版本新增了完整的 AI 跑分資料來源切換功能，讓您可以：

1. **動態抓取 8 個公開基準測試庫**的實測 token/s 數據
2. **前端篩選列加入「AI來源」滾輪控件**，支援多選模式
3. **智能顯示邏輯**：優先顯示選中來源的實測數據（無括號），若無則退回公式推算值（有括號）

### 快速開始

```bash
# 執行完整建庫流程
python run_all.py

# 開啟網頁前端
python -m http.server 8000
# 然後訪問 http://localhost:8000
```

### 詳細文件

- [安裝與使用指南](INSTALL_GUIDE_v3.8.3.md)
- [開發總結](DEVELOPMENT_SUMMARY_v3.8.3.md)
- [變更記錄](CHANGELOG_v3.8.3.md)
- [檔案清單](FILE_MANIFEST_v3.8.3.txt)

### 核心鐵則遵守

✅ **零寫死**：所有 AI 來源定義於 `fetch_ai_benchmarks.py`，前端從 `data.json` 動態讀取  
✅ **推算加括號**：公式推算值顯示為 `(XX.X) t/s`，實測數據顯示為 `XX.X t/s`  
✅ **每段 ≤45 行**：`fetch_ai_benchmarks.py` 分為 3 段，每段都有雙向區塊分隔註解  
✅ **動態抓取**：從 GitHub/LocalMaxxing 動態抓取，不寫死硬體分數

---
