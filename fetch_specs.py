import urllib.request
import csv
import io
import json
import os

CACHE_FILE = "cache_specs.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

CPU_SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

GPU_SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

def download_csv(urls):
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                text = resp.read().decode("utf-8", errors="ignore")
                reader = csv.DictReader(io.StringIO(text))
                rows = list(reader)
                if len(rows) > 20:
                    print(f"成功讀取規格來源: {url} ({len(rows)} 筆)")
                    return rows
        except Exception as e:
            print(f"來源連線略過 ({url}): {e}")
    return []

def main():
    old_data = {"cpu": [], "gpu": []}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            pass

    cpu_rows = download_csv(CPU_SOURCES)
    gpu_rows = download_csv(GPU_SOURCES)

    final_data = {
        "cpu": cpu_rows if cpu_rows else old_data.get("cpu", []),
        "gpu": gpu_rows if gpu_rows else old_data.get("gpu", [])
    }

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)
    print(f"cache_specs.json 儲存完成 (CPU: {len(final_data['cpu'])}, GPU: {len(final_data['gpu'])})")

if __name__ == "__main__":
    main()
