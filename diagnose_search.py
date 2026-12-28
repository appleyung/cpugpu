#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys

print("=" * 60)
print("搜尋功能診斷工具")
print("=" * 60)
print()

# 1. 檢查 data.json
print("【1】檢查資料檔案...")
try:
    with open('data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"  ✅ data.json 載入成功，共 {len(data)} 筆資料")
except Exception as e:
    print(f"  ❌ data.json 載入失敗: {e}")
    sys.exit(1)

# 2. 檢查 app.js 中的關鍵函數
print("\n【2】檢查 app.js 關鍵函數...")
with open('app.js', 'r', encoding='utf-8') as f:
    app_content = f.read()

checks = {
    'matchItem 函數': 'function matchItem(d, skipKey = "")',
    'applyFilter 函數': 'function applyFilter()',
    'searchEl.oninput': 'searchEl.oninput = e =>',
    'window.applyFilter': 'window.applyFilter = function()',
    'originalApplyFilter': 'const originalApplyFilter = applyFilter;'
}

for name, pattern in checks.items():
    if pattern in app_content:
        print(f"  ✅ {name} 存在")
    else:
        print(f"  ❌ {name} 缺失")

# 3. 測試搜尋邏輯
print("\n【3】測試搜尋邏輯...")
test_queries = ['570', '876', 'EPYC']

for query in test_queries:
    query_lower = query.lower()
    
    # 模擬 matchItem 的搜尋邏輯
    matches = []
    for d in data:
        name_str = str(d.get('name', '')).lower()
        
        # 建立完整 blob
        fields = ['name', 'series', 'architecture', 'isa', 'codename', 
                  'die_layout', 'die_layout2', 'core_layout', 'socket',
                  'igpu_model', 'igpu_cores', 'memory_type', 'max_memory_speed',
                  'memory_type2', 'max_memory_speed2', 'bandwidth', 'bus_width',
                  'pcie', 'pcie2', 'tdp', 'max_turbo_power', 'tjmax', 
                  'process', 'l3_cache', 'npu_ai', 'launch_date', 'platform', 'brand']
        
        blob_parts = []
        for field in fields:
            val = d.get(field)
            if val:
                blob_parts.append(str(val))
        
        full_blob = ' '.join(blob_parts).replace('®', '').replace('™', '').lower()
        
        # 檢查是否匹配
        terms = [t.strip() for t in query_lower.split('.') if t.strip()]
        
        # 第一層：檢查型號名稱
        if all(t in name_str for t in terms):
            matches.append(d)
            continue
        
        # 第二層：檢查完整 blob
        if all(t in full_blob for t in terms):
            matches.append(d)
    
    print(f"\n  搜尋 '{query}': 找到 {len(matches)} 個結果")
    
    # 顯示前 5 個結果
    for m in matches[:5]:
        print(f"    - {m.get('name', 'N/A')}")
    
    if len(matches) > 5:
        print(f"    ... 還有 {len(matches) - 5} 個")

# 4. 檢查 EPYC 9965 是否會匹配 "570"
print("\n【4】特別檢查 EPYC 9965...")
epyc_matches = [d for d in data if 'EPYC 9965' in str(d.get('name', ''))]
if epyc_matches:
    d = epyc_matches[0]
    name_str = str(d.get('name', '')).lower()
    print(f"  EPYC 9965 的名稱: '{d.get('name')}'")
    print(f"  名稱中是否包含 '570': {'570' in name_str}")
    
    # 檢查所有欄位
    has_570 = False
    for k, v in d.items():
        if v and '570' in str(v).lower():
            print(f"  ⚠️  欄位 '{k}' 包含 '570': {v}")
            has_570 = True
    
    if not has_570:
        print("  ✅ EPYC 9965 的所有欄位都不包含 '570'")

print("\n" + "=" * 60)
print("診斷完成")
print("=" * 60)
print()
print("如果診斷結果顯示正確，問題應該是瀏覽器快取。")
print("請使用 Ctrl+F5 強制重新載入頁面。")
