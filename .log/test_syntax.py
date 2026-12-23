#!/usr/bin/env python3
"""語法檢查腳本"""
import ast
import sys

files_to_check = [
    "fetch_ai_benchmarks.py",
    "merge_and_build.py", 
    "run_all.py",
    "spec_utils.py"
]

errors = []
for fname in files_to_check:
    try:
        with open(fname, "r", encoding="utf-8") as f:
            source = f.read()
        ast.parse(source)
        print(f"✓ {fname}: 語法正確")
    except SyntaxError as e:
        errors.append(f"{fname}: {e}")
        print(f"✗ {fname}: 語法錯誤 - {e}")
    except Exception as e:
        errors.append(f"{fname}: {e}")
        print(f"✗ {fname}: 錯誤 - {e}")

if errors:
    print(f"\n發現 {len(errors)} 個錯誤")
    sys.exit(1)
else:
    print("\n✓ 所有 Python 檔案語法檢查通過")
