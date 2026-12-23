#!/bin/bash
# SiliconBench Pro v3.8.3 驗證腳本

echo "=== SiliconBench Pro v3.8.3 檔案驗證 ==="
echo ""

# 檢查新增檔案
echo "1. 檢查新增檔案："
for f in fetch_ai_benchmarks.py CHANGELOG_v3.8.3.md DEVELOPMENT_SUMMARY_v3.8.3.md; do
    if [ -f "$f" ]; then
        lines=$(wc -l < "$f")
        echo "   ✓ $f ($lines 行)"
    else
        echo "   ✗ $f (缺失)"
    fi
done
echo ""

# 檢查修改檔案
echo "2. 檢查修改檔案："
for f in run_all.py merge_and_build.py index.html app.js; do
    if [ -f "$f" ]; then
        lines=$(wc -l < "$f")
        echo "   ✓ $f ($lines 行)"
    else
        echo "   ✗ $f (缺失)"
    fi
done
echo ""

# 檢查關鍵修改
echo "3. 驗證關鍵修改："

# run_all.py 是否包含 fetch_ai_benchmarks.py
if grep -q "fetch_ai_benchmarks.py" run_all.py; then
    echo "   ✓ run_all.py 已加入 fetch_ai_benchmarks.py"
else
    echo "   ✗ run_all.py 缺少 fetch_ai_benchmarks.py"
fi

# merge_and_build.py 是否包含 load_ai_benchmarks_cache
if grep -q "load_ai_benchmarks_cache" merge_and_build.py; then
    echo "   ✓ merge_and_build.py 已加入 load_ai_benchmarks_cache"
else
    echo "   ✗ merge_and_build.py 缺少 load_ai_benchmarks_cache"
fi

# index.html 是否包含 aiSourceDial
if grep -q "aiSourceDial" index.html; then
    echo "   ✓ index.html 已加入 aiSourceDial 控件"
else
    echo "   ✗ index.html 缺少 aiSourceDial 控件"
fi

# app.js 是否包含 aiSource state
if grep -q "aiSource: new Set()" app.js; then
    echo "   ✓ app.js 已加入 aiSource state"
else
    echo "   ✗ app.js 缺少 aiSource state"
fi

# app.js 是否包含 aiSourceDial DialWheel
if grep -q "aiSourceDial" app.js; then
    echo "   ✓ app.js 已加入 aiSourceDial 滾輪"
else
    echo "   ✗ app.js 缺少 aiSourceDial 滾輪"
fi

echo ""
echo "=== 驗證完成 ==="
