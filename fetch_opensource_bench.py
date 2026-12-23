# ======== [1/2] 開源 CPU 基準 CSV（多核/單核）動態解析器 ========
import csv, io, json, re
from spec_utils import fetch_text, build_url, norm_key, safe_float

def fetch_openbenchmarking_cpu():
    cpu_scores, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    try:
        rd = csv.reader(io.StringIO(fetch_text(build_url(gh, "/felixsteinke/cpu-spec-dataset/main/dataset/benchmark-cpus.csv"), timeout=25)))
        hdr = next(rd, [])
        hmap = {re.sub(r"[^a-z0-9]", "", h.lower()): i for i, h in enumerate(hdr)}
        idx_mc = hmap.get("cpumark", hmap.get("multicore", -3))
        idx_sc = hmap.get("threadmark", hmap.get("singlecore", -2))
        for r in rd:
            if len(r) < 4: continue
            k = norm_key(r[0])
            mc = int(safe_float(r[idx_mc] if idx_mc < len(r) else r[-3]))
            sc = int(safe_float(r[idx_sc] if idx_sc < len(r) else r[-2]))
            if k and (mc > 0 or sc > 0):
                cur = cpu_scores.setdefault(k, {"multi": 0, "single": 0})
                if mc > cur["multi"]: cur["multi"] = mc
                if sc > cur["single"]: cur["single"] = sc
    except Exception as e:
        print(f"▲ CPU 基準 CSV 讀取異常: {e}")
    return cpu_scores
# ======== [1/2] CPU 基準解析器結束 ========

# ======== [2/2] 開源 GPU 基準 CSV 與 Blender 雙向抓取輸出 ========
def fetch_blender_gpu():
    gpu_scores, gh = {}, ".".join(["raw", "githubusercontent", "com"])
    for path in ["/felixsteinke/gpu-spec-dataset/main/dataset/benchmark-gpus.csv", "/felixsteinke/cpu-spec-dataset/main/dataset/benchmark-gpus.csv"]:
        try:
            rd = csv.reader(io.StringIO(fetch_text(build_url(gh, path), timeout=20)))
            hdr = next(rd, [])
            for r in rd:
                if len(r) < 3: continue
                k = norm_key(r[0])
                nums = [int(safe_float(x)) for x in r[-4:] if 100 <= safe_float(x) <= 200000]
                if k and nums and max(nums) > gpu_scores.get(k, 0):
                    gpu_scores[k] = max(nums)
        except Exception: pass
    return gpu_scores

def run():
    cpu_data = fetch_openbenchmarking_cpu()
    gpu_data = fetch_blender_gpu()
    with open("cache_opensource_bench.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": cpu_data, "gpu": gpu_data}, f, ensure_ascii=False, indent=2)
    print(f"cache_opensource_bench.json 開源跑分抓取完成: CPU {len(cpu_data)} 筆, GPU {len(gpu_data)} 筆")

if __name__ == "__main__": run()
# ======== [2/2] 腳本結束 ========
