# ======== [1/1] 全自動排程總控腳本 (依序抓取快取並執行 38 欄建庫) ========
import subprocess, sys

scripts = [
    "fetch_apple.py",
    "fetch_cpu_amd.py",
    "fetch_cpu_nvidia.py",
    "fetch_cpu_intel.py",
    "fetch_gpu_amd.py",
    "fetch_gpu_nvidia.py",
    "fetch_gpu_intel.py",
    "fetch_opensource_bench.py",
    "fetch_ai_benchmarks.py",
    "merge_and_build.py"
]

for s in scripts:
    print(f"=== 正在執行 {s} ===", flush=True)
    res = subprocess.run([sys.executable, s])
    if res.returncode != 0:
        print(f"⚠️ 警告: {s} 執行異常 (exit code {res.returncode})")
        if s == "merge_and_build.py":
            sys.exit(res.returncode)
# ======== [1/1] 排程總控結束 ========
