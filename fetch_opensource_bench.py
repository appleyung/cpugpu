# ======== [1/2] 動態抓取開源 CPU 多核/單核基準與初始化儲存結構 ========
import csv, io, json, re, statistics, urllib.request
from spec_utils import fetch_text, build_url, norm_key, safe_float

def fetch_opensource_cpus():
    cpu_map = {}
    gh_raw = ".".join(["raw", "githubusercontent", "com"])
    for p in ["/felixsteinke/cpu-spec-dataset/main/benchmark-cpus.csv", "/openbenchmarking/openbenchmarking.org/master/data/cpu-benchmarks.csv"]:
        try:
            raw = fetch_text(build_url(gh_raw, p), timeout=20)
            for r in csv.DictReader(io.StringIO(raw)):
                name = r.get("name") or r.get("cpu") or r.get("processor") or ""
                k = norm_key(name)
                mc = int(safe_float(r.get("multi") or r.get("multicore") or r.get("score") or 0))
                sc = int(safe_float(r.get("single") or r.get("singlecore") or 0))
                if k and mc > 0:
                    prev = cpu_map.get(k, {"multi": 0, "single": 0})
                    cpu_map[k] = {"multi": max(prev["multi"], mc), "single": max(prev["single"], sc)}
        except Exception:
            pass
    try:
        with open("cache_opensource_bench.json", "r", encoding="utf-8") as f:
            old_cpu = json.load(f).get("cpu", {})
            if len(cpu_map) < len(old_cpu): cpu_map = old_cpu
    except Exception:
        pass
    return cpu_map
# ======== [1/2] 開源 CPU 基準抓取結束 ========

# ======== [2/2] 動態解析 Blender Open Data 網頁內嵌 JSON 與 GitHub 開源 GPU 基準 ========
def fetch_opensource_gpus():
    buckets, gpu_map = {}, {}
    od_host, gh_api, gh_raw = ".".join(["opendata", "blender", "org"]), ".".join(["api", "github", "com"]), ".".join(["raw", "githubusercontent", "com"])
    for path in ["/benchmarks/query/?group_by=device_name&compute_type=HIP&compute_type=CUDA&compute_type=OPTIX&compute_type=ONEAPI&compute_type=METAL", "/"]:
        try:
            html = fetch_text(build_url(od_host, path), timeout=25)
            for m in re.finditer(r'\{[^{}]*"device_name"\s*:\s*"([^"]+)"[^{}]*\}', html):
                blk, dev = m.group(0), re.sub(r"\s+", " ", m.group(1)).strip()
                ms = re.search(r'"(?:score|median|value)"\s*:\s*(\d+(?:\.\d+)?)', blk)
                if dev and ms and float(ms.group(1)) > 0: buckets.setdefault(dev, []).append(float(ms.group(1)))
            if buckets: break
        except Exception as e:
            print(f"[Blender 連線提示] {path}: {e}")
    try:
        q = urllib.parse.urlencode({"q": "filename:benchmark-gpus.csv OR filename:gpu-benchmarks.csv"})
        for it in json.loads(fetch_text(build_url(gh_api, "/search/code", q), timeout=20)).get("items", [])[:5]:
            raw_p = "/" + it["repository"]["full_name"] + "/" + it.get("sha", "main") + "/" + it["path"]
            for r in csv.DictReader(io.StringIO(fetch_text(build_url(gh_raw, raw_p), timeout=20))):
                dev = str(r.get("name") or r.get("gpu") or r.get("device") or r.get("model") or "").strip()
                sc = safe_float(r.get("score") or r.get("median") or r.get("g3d") or r.get("vulkan") or r.get("opencl") or 0)
                if dev and sc > 0: buckets.setdefault(dev, []).append(sc)
    except Exception:
        pass
    for dev, vals in buckets.items():
        gpu_map[dev] = int(round(statistics.median(vals)))
    return gpu_map

if __name__ == "__main__":
    cpus, gpus = fetch_opensource_cpus(), fetch_opensource_gpus()
    with open("cache_opensource_bench.json", "w", encoding="utf-8") as f:
        json.dump({"cpu": cpus, "gpu": gpus}, f, ensure_ascii=False, indent=2)
    print(f"=== 開源基準更新完成：CPU {len(cpus)} 筆、GPU/內顯 {len(gpus)} 筆 ===")
# ======== [2/2] 開源 GPU/內顯基準抓取結束 ========
