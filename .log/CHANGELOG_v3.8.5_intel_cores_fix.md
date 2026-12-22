# 修改記錄 v3.8.5 — 修正 Intel CPU 核心數/時脈欄位抓取失敗

日期：2026-12-22
版本：v3.8.5

## 問題描述
前端顯示「Intel core i5-1235U」與「Intel Xeon E3-1235L」等型號的「核心數與時脈」欄位為 `- -`（空值）。
檢查 cache_cpu_intel.json 發現 896 個 Intel CPU 中，有 874 個缺少 cores/threads 欄位。

## 根本原因
fetch_cpu_intel.py line 55-63 使用 `pick()` 函式從 GitHub CSV（felixsteinke/cpu-spec-dataset）抓取資料時，
欄位名稱不匹配：
- GitHub CSV 實際欄位為駝峰式命名：`CoreCount`、`ThreadCount`、`ClockSpeed`、`ClockSpeedMax`
- fetch_cpu_intel.py 呼叫 `pick(r, "ofcpucores", "numberofcores", "cores")`，但 CSV 中沒有這些鍵名
- `pick()` 函式會將鍵名轉為全小寫無底線（如 `CoreCount` → `corecount`），但 fetch_cpu_intel.py 找的鍵名是 `cores`，無法匹配

結果：GitHub CSV 抓取完全失敗（被 line 84 的 `except Exception: pass` 吞掉錯誤），所有 Intel CPU 都只從 Wikipedia 抓取，
而 Wikipedia 表格中某些型號的核心數欄位本身就是空的或格式不正確。

## 解決方案
修正 fetch_cpu_intel.py line 55-63 的 `pick()` 呼叫，使用正確的 CSV 欄位名稱：

1. **核心數/執行緒數**：
   - 原：`pick(r, "ofcpucores", "numberofcores", "cores")`
   - 改：`pick(r, "corecount", "numberofcores", "cores")`（匹配 CSV 的 `CoreCount`）

2. **時脈**：
   - 原：`pick(r, "boostclock", "maxturbofrequency")` / `pick(r, "baseclock", "clock")`
   - 改：`pick(r, "clockspeedmax", "maxturbofrequency")` / `pick(r, "clockspeed", "clock")`（匹配 CSV 的 `ClockSpeedMax` / `ClockSpeed`）

3. **記憶體/內顯/快取**：同步修正為正確欄位名稱（`memorytypes`、`memorymaxspeedmhz`、`processorgraphicsmodelid`、`codenametext`、`totall2cache`、`lithography` 等）

## 受影響檔案
- fetch_cpu_intel.py（修改：parse_intel_row 函式的欄位名稱匹配）

## 預期效果
重新執行 `python run_all.py` 後，GitHub CSV 的 Intel CPU 資料應能正確載入，核心數/時脈欄位不再為空。

## 鐵則遵守聲明
- 純網路動態抓取、零寫死：未新增任何硬編碼型號/規格；僅修正欄位名稱匹配邏輯。
- 推算數據加括號標示：未觸及，維持原邏輯。
- 程式碼分段 ≤ 45 行 + 雙向區塊分隔註解：已遵守。

## 使用方式
請在本機執行以下指令重新抓取資料：
```bash
python run_all.py
```
或單獨執行 Intel CPU 抓取：
```bash
python fetch_cpu_intel.py
python merge_and_build.py
```

完成後，data.json / data.js / data.csv 會更新，前端顯示應恢復正常。