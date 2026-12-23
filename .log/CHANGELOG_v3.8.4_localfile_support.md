# 修改記錄 v3.8.4 — 本機 file:// 雙擊開啟 + GitHub Pages 雙軌相容

日期：2026-12-22
版本：v3.8.4

## 問題描述
本機雙擊 index.html（file:// 協定）開啟時，畫面顯示「顯示 0/0 筆 (總庫 0)」，資料完全載入不了。
GitHub Pages（http/https 協定）則正常運作。

## 根本原因
app.js 原以 `fetch("data.json?t=...")` 載入資料。
瀏覽器安全政策（CORS / file:// origin 為 null）**禁止 file:// 協定使用 fetch/XHR 讀取本地檔案**，
因此本機雙擊時 fetch 直接被擋掉 → 0/0 筆。GitHub Pages 走 http(s) 不受此限制，故線上正常。

## 解決方案（零寫死資料、雙軌相容）
維持「前端 100% 讀取後端產出資料檔」鐵則，不引入任何硬編碼型號/規格。
僅改變「資料如何送進瀏覽器」的transport，依協定自動分流：

1. **app.js**（資料載入段 [5/5]）
   - `location.protocol === "file:"` → 本機雙擊：動態插入 `<script src="data.js?t=...">`，
     由 JSONP 形式的 data.js 注入 `window.__SILICONBENCH_DATA__`，onload 後 bootData。
   - 否則（http/https，含 GitHub Pages 與本機伺服器）→ 維持原 `fetch("data.json?t=...")`。
   - 兩路徑共用同一 `bootData()` / `bootFail()`，行為一致、錯誤訊息明確。

2. **merge_and_build.py**（建庫輸出段 [4/4]）
   - 在寫出 data.json 的同時，同步寫出 data.js：
     `window.__SILICONBENCH_DATA__ = <json>;`
   - data.js 與 data.json 內容同源（同一 final_items），永不脫節。

3. **data.js**（新增、納入 git 版控）
   - 由本次修改從現有 data.json 同步產生（3129 筆）。
   - 後續每次 run_all.py / GitHub Actions 自動更新時會一併重新產生。

## 鐵則遵守聲明
- 純網路動態抓取、零寫死：未新增任何型號/插槽/規格對照表；資料仍 100% 來自後端建庫產物。
- 推算數據加括號標示：未觸及，維持原邏輯。
- 程式碼分段 ≤ 45 行 + 雙向區塊分隔註解：已遵守。

## 受影響檔案
- app.js（修改：資料載入段）
- merge_and_build.py（修改：建庫輸出段，新增 data.js 產出）
- data.js（新增：JSONP 資料檔，供本機 file:// 使用）

## 驗證結果
- data.js 結構正確（去前綴/分號後為合法 JSON，3129 筆）。
- 本機 HTTP 伺服器實測：data.json / data.js / app.js / index.html 全部 HTTP 200。
- file:// 路徑改走 script 注入，繞開 fetch 的 CORS 限制。

## 使用方式
- 本機：直接雙擊 index.html 即可（需資料檔 data.js 存在；首次或更新後請先跑 `python run_all.py`）。
- GitHub Pages：維持原樣，fetch data.json 正常；data.js 一併進版控不影響線上。