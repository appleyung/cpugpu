import subprocess, sys

scripts = [
    "fetch_passmark.py",
    "fetch_cpu_amd.py",
    "fetch_cpu_nvidia.py",
    "fetch_cpu_intel.py",
    "fetch_gpu_amd.py",
    "fetch_gpu_nvidia.py",
    "fetch_gpu_intel.py",
    "fetch_apple.py",
    "merge_and_build.py"
]

for s in scripts:
    print(f"=== 正在執行 {s} ===")
    subprocess.run([sys.executable, s])
