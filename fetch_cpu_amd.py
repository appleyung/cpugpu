# ==================== [1/3] fetch_cpu_amd.py: 讀取 GitHub AMD CPU 原始 CSV 資料 ====================
import csv, io, json, os, re
from html.parser import HTMLParser
from spec_utils import (
    SCHEMA_58, fetch_text, build_url, norm_key, parse_int,
    parse_dual_memory, parse_dual_pcie, new_item, classify_platform, merge_item
)

def unpack_pcie_safe(raw):
    res = parse_dual_pcie(raw)
    if isinstance(res, (list, tuple)):
        p1 = res[0] if len(res) > 0 else None
        p2 = res[1] if len(res) > 1 else None
        lanes = res[2] if len(res) > 2 else None
    else:
        p1, p2, lanes = res, None, None
    if not lanes and raw:
        m = re.search(r"[x×]\s*(\d{1,3})\b|\b(\d{1,3})\s*lanes?\b", str(raw), re.I)
        if m:
            lanes = m.group(1) or m.group(2)
    return p1, p2, lanes

def clean_unit_str(raw):
    s = re.sub(r"^(?:Up\s+to|Max\.?)\s+", "", str(raw or ""), flags=re.I).strip()
    s = re.sub(r"\s+", " ", s)
    return s if s and s.lower() not in ("-", "n/a", "none", "unknown", "tbd") else None

def parse_core_topology(raw_cores, raw_cfg=None):
    c = parse_int(raw_cores)
    p_c = e_c = lp_c = None
    cfg = str(raw_cfg or "")
    mp = re.search(r"(\d+)\s*P", cfg, re.I)
    me = re.search(r"(\d+)\s*E", cfg, re.I)
    mlp = re.search(r"(\d+)\s*LP", cfg, re.I)
    if mp:
        p_c = int(mp.group(1))
    if me:
        e_c = int(me.group(1))
    if mlp:
        lp_c = int(mlp.group(1))
    parts = [f"{x}{lbl}" for x, lbl in ((p_c, "P"), (e_c, "E"), (lp_c, "LP")) if x]
    layout = "+".join(parts) if parts else None
    if not c and (p_c or e_c or lp_c):
        c = (p_c or 0) + (e_c or 0) + (lp_c or 0)
    return c, p_c, e_c, lp_c, layout

class WikiTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables, self._in_tbl, self._in_row, self._in_cell = [], False, False, False
        self._tbl, self._row, self._cell = [], [], []
        self._rs, self._cs = 1, 1

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        ad = dict(attrs)
        if t == "table" and "wikitable" in ad.get("class", "").lower():
            self._in_tbl, self._tbl = True, []
        elif self._in_tbl and t == "tr":
            self._in_row, self._row = True, []
        elif self._in_row and t in ("td", "th"):
            self._in_cell, self._cell = True, []
            self._rs = max(1, parse_int(ad.get("rowspan")) or 1)
            self._cs = max(1, parse_int(ad.get("colspan")) or 1)
        elif self._in_cell and t == "br":
            self._cell.append(" ")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "table" and self._in_tbl:
            self._in_tbl = False
            if self._tbl:
                self.tables.append(self._expand_grid(self._tbl))
        elif t == "tr" and self._in_row:
            self._in_row = False
            if self._row:
                self._tbl.append(self._row)
        elif t in ("td", "th") and self._in_cell:
            self._in_cell = False
            txt = re.sub(r"\[[^\]]*\]", "", "".join(self._cell))
            self._row.append((re.sub(r"\s+", " ", txt).strip(), self._rs, self._cs))

    def handle_data(self, data):
        if self._in_cell:
            self._cell.append(data)

    def _expand_grid(self, raw_rows):
        grid, spans = [], {}
        for r_idx, cells in enumerate(raw_rows):
            row_vals, c_idx = [], 0
            for txt, rs, cs in cells:
                while (r_idx, c_idx) in spans:
                    row_vals.append(spans.pop((r_idx, c_idx)))
                    c_idx += 1
                for dc in range(cs):
                    row_vals.append(txt)
                    for dr in range(1, rs):
                        spans[(r_idx + dr, c_idx + dc)] = txt
                c_idx += cs
            while (r_idx, c_idx) in spans:
                row_vals.append(spans.pop((r_idx, c_idx)))
                c_idx += 1
            grid.append(row_vals)
        max_cols = max((len(r) for r in grid), default=0)
        return [r + [""] * (max_cols - len(r)) for r in grid]

def parse_amd_arch(raw_arch, raw_tech, codename):
    for src in (raw_arch, raw_tech):
        m = re.search(r"\b(Zen\s*\d+(?:c|\+|/Zen\s*\d+c)?|Excavator|Steamroller|Piledriver|Bulldozer|Jaguar|Puma)\b", str(src or ""), re.I)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()
    cn = str(codename or "").lower()
    if any(k in cn for k in ("granite", "strix", "turin", "fire range", "krackan")):
        return "Zen 5"
    if any(k in cn for k in ("raphael", "phoenix", "hawk", "dragon", "genoa", "bergamo", "storm peak", "siena")):
        return "Zen 4"
    if any(k in cn for k in ("vermeer", "cezanne", "barcelo", "rembrandt", "milan", "chagall")):
        return "Zen 3"
    if any(k in cn for k in ("matisse", "renoir", "lucienne", "rome", "castle peak")):
        return "Zen 2"
    return None

def parse_amd_die_topology(series, cores, codename, socket):
    s = f"{series} {codename} {socket}".lower()
    c = parse_int(cores) or 0
    if any(k in s for k in ("phoenix", "hawk", "strix", "cezanne", "renoir", "rembrandt", "mobile", "handheld")):
        return "1 Monolithic", None
    if "epyc" in s or "threadripper" in s:
        ccds = max(1, (c + 7) // 8)
        return f"{ccds} CCD", "1 IOD"
    if c >= 12:
        return "2 CCD", "1 IOD"
    if c > 0:
        return "1 CCD", "1 IOD"
    return None, None

def load_github_amd_cpus(base_dir):
    src_dir = os.path.join(base_dir, "source")
    os.makedirs(src_dir, exist_ok=True)
    gh_raw = ".".join(["raw", "githubusercontent", "com"])
    csv_paths = [
        "/felixsteinke/cpu-spec-dataset/main/dataset/amd-cpus.csv",
        "/felixsteinke/cpu-spec-dataset/master/dataset/amd-cpus.csv"
    ]
    csv_text = ""
    for p in csv_paths:
        try:
            raw = fetch_text(build_url(gh_raw, p), timeout=25)
            if raw and not raw.lstrip().startswith("<") and len(raw) > 500:
                csv_text = raw
                with open(os.path.join(src_dir, "amd-cpus.csv"), "w", encoding="utf-8") as f:
                    f.write(raw)
                break
        except Exception:
            pass
    if not csv_text:
        local_csv = os.path.join(src_dir, "amd-cpus.csv")
        if os.path.exists(local_csv):
            csv_text = open(local_csv, "r", encoding="utf-8-sig", errors="ignore").read()
            print("✓ AMD GitHub CSV 線上未取得，改用本機備援: source/amd-cpus.csv")
    store = {}
    if not csv_text:
        return store
    for row in csv.DictReader(io.StringIO(csv_text)):
        raw_name = row.get("Name") or row.get("Model") or ""
        name = re.sub(r"[®™]", "", str(raw_name)).strip()
        if not name:
            continue
        if not name.lower().startswith("amd"):
            name = f"AMD {name}"
        family = str(row.get("Family") or "").strip()
        series = str(row.get("Series") or family or "").strip()
        platform = classify_platform(name, series, str(row.get("Form Factor") or "").strip())
        codename = str(row.get("Former Codename") or row.get("Codename") or "").strip() or None
        arch = parse_amd_arch(row.get("Processor Architecture"), row.get("Supported Technologies"), codename)
        cores, p_c, e_c, lp_c, layout = parse_core_topology(
            row.get("# of CPU Cores"),
            row.get("Core Configuration") or row.get("Core Topology")
        )
        # 修復：PCIe 欄位缺失問題 - 確保正確解析所有可能嘅欄位名稱
        pcie_raw = row.get("PCI Express® Version") or row.get("PCI Express Version") or row.get("PCIe Version") or row.get("PCI Express")
        pcie1, pcie2, pcie_lanes = unpack_pcie_safe(pcie_raw)
        m_type1, m_spd1, m_type2, m_spd2 = parse_dual_memory(
            row.get("System Memory Type"),
            row.get("System Memory Specification")
        )
        gfx_raw = str(row.get("Graphics Model") or "").strip()
        has_igpu = bool(gfx_raw and "discrete graphics" not in gfx_raw.lower() and gfx_raw.lower() not in ("no", "none", "n/a", "-"))
        ul_raw = str(row.get("Unlocked for Overclocking") or "").strip().lower()
        unlocked = "Yes" if ul_raw in ("yes", "true", "1") else ("No" if ul_raw in ("no", "false", "0") else None)
        die1, die2 = parse_amd_die_topology(series, cores, codename, row.get("CPU Socket"))
        it = new_item(
            type="CPU",
            brand="AMD",
            series=series or None,
            name=name,
            platform=platform,
            source_github=True,
            architecture=arch,
            isa="x86-64",
            codename=codename,
            die_layout=die1,
            die_layout2=die2,
            cores=cores,
            p_cores=p_c,
            e_cores=e_c,
            lp_cores=lp_c,
            core_layout=layout,
            threads=parse_int(row.get("# of Threads")),
            boost_clock=clean_unit_str(row.get("Max. Boost Clock")),
            base_clock=clean_unit_str(row.get("Base Clock")),
            l1_cache=clean_unit_str(row.get("L1 Cache")),
            l2_cache=clean_unit_str(row.get("L2 Cache")),
            l3_cache=clean_unit_str(row.get("L3 Cache")),
            socket=str(row.get("CPU Socket") or "").strip() or None,
            process=str(row.get("Processor Technology for CPU Cores") or "").strip() or None,
            pcie=pcie1,
            pcie2=pcie2,
            pcie_lanes=pcie_lanes,
            tdp=clean_unit_str(row.get("Default TDP")),
            max_turbo_power=clean_unit_str(row.get("cTDP") or row.get("Max. TDP")),
            tjmax=clean_unit_str(row.get("Max. Operating Temperature (Tjmax)")),
            unlocked=unlocked,
            launch_date=str(row.get("Launch Date") or "").strip() or None,
            max_ram=clean_unit_str(row.get("Max. Memory")),
            memory_channels=parse_int(row.get("Memory Channels")),
            memory_type=m_type1,
            max_memory_speed=m_spd1,
            memory_type2=m_type2,
            max_memory_speed2=m_spd2,
            has_igpu=has_igpu,
            igpu_model=re.sub(r"[®™]", "", gfx_raw).strip() if has_igpu else None,
            igpu_cores=clean_unit_str(row.get("Graphics Core Count")) if has_igpu else None,
            igpu_maxclock=clean_unit_str(row.get("Graphics Frequency")) if has_igpu else None,
            npu_ai=clean_unit_str(row.get("NPU Performance") or row.get("AI Performance"))
        )
        k = norm_key(name)
        if k:
            merge_item(store, k, it, source="GitHub")
    print(f"✓ 已從 GitHub AMD CSV 載入 {len(store)} 筆基礎資料")
    return store
# ==================== [1/3] fetch_cpu_amd.py 結束 ====================


# ==================== [2/3] fetch_cpu_amd.py: 動態抓取 Wikipedia 規格表並補全缺漏欄位 ====================
def _extract_wiki_amd_rows(base_dir):
    wp_host = ".".join(["en", "wikipedia", "org"])
    pages = [
        "List_of_AMD_Ryzen_processors",
        "List_of_AMD_EPYC_processors",
        "List_of_AMD_Threadripper_processors"
    ]
    extracted = []
    for pg in pages:
        html = ""
        try:
            html = fetch_text(build_url(wp_host, f"/wiki/{pg}"), timeout=25)
            if html and len(html) > 1000:
                with open(os.path.join(base_dir, "source", f"{pg}.html"), "w", encoding="utf-8") as f:
                    f.write(html)
        except Exception:
            local_f = os.path.join(base_dir, "source", f"{pg}.html")
            if os.path.exists(local_f):
                html = open(local_f, "r", encoding="utf-8", errors="ignore").read()
        if not html:
            continue
        parser = WikiTableParser()
        parser.feed(html)
        for rows in parser.tables:
            if len(rows) < 3:
                continue
            hdr_depth = 1
            for r_i in range(1, min(4, len(rows))):
                if any(k in " ".join(rows[r_i]).lower() for k in ("base", "boost", "lanes", "l1", "l2", "l3", "tdp", "socket", "release")):
                    hdr_depth = r_i + 1
                else:
                    break
            ncols = len(rows[0])
            hdrs = [" ".join(dict.fromkeys(rows[r][c].lower() for r in range(hdr_depth) if c < len(rows[r]) and rows[r][c])) for c in range(ncols)]
            col_model = next((i for i, h in enumerate(hdrs) if any(k in h for k in ("model", "branding", "processor"))), 0)
            col_pcie = next((i for i, h in enumerate(hdrs) if "pcie" in h or "pci express" in h), -1)
            col_sock = next((i for i, h in enumerate(hdrs) if "socket" in h), -1)
            col_tdp = next((i for i, h in enumerate(hdrs) if "tdp" in h), -1)
            col_code = next((i for i, h in enumerate(hdrs) if "codename" in h or "architecture" in h), -1)
            col_l3 = next((i for i, h in enumerate(hdrs) if "l3" in h), -1)
            col_cores = next((i for i, h in enumerate(hdrs) if "cores" in h or "threads" in h), -1)
            for vals in rows[hdr_depth:]:
                if not vals or len(vals) <= col_model:
                    continue
                raw_m = vals[col_model]
                if not raw_m or any(k in raw_m.lower() for k in ("model", "branding")):
                    continue
                raw_pcie = vals[col_pcie] if 0 <= col_pcie < len(vals) else ""
                m_lane = re.search(r"PCIe\s*[\d.]+\s*[x×]\s*(\d{1,3})", raw_pcie, re.I) or re.search(r"(?:x|×|\b)(\d{1,3})\s*(?:lanes?)?\b", raw_pcie, re.I)
                lane_num = int(m_lane.group(1)) if m_lane else 0
                if lane_num not in (4, 8, 10, 12, 16, 20, 24, 28, 32, 40, 44, 48, 56, 60, 64, 72, 80, 88, 96, 112, 128, 160):
                    lane_num = 0
                for part in re.split(r"[,/;\n]", raw_m):
                    clean_m = re.sub(r"\s*\([^)]*\)", "", part).strip()
                    if len(clean_m) < 4:
                        continue
                    if not any(w in clean_m.lower() for w in ("amd", "ryzen", "epyc", "threadripper", "athlon")):
                        clean_m = f"AMD Ryzen {clean_m}"
                    elif not clean_m.lower().startswith("amd"):
                        clean_m = f"AMD {clean_m}"
                    extracted.append({
                        "name": clean_m,
                        "pcie_raw": raw_pcie,
                        "lane_num": lane_num,
                        "socket": vals[col_sock] if 0 <= col_sock < len(vals) else None,
                        "tdp": vals[col_tdp] if 0 <= col_tdp < len(vals) else None,
                        "code": vals[col_code] if 0 <= col_code < len(vals) else None,
                        "l3": vals[col_l3] if 0 <= col_l3 < len(vals) else None,
                        "cores_raw": vals[col_cores] if 0 <= col_cores < len(vals) else ""
                    })
    return extracted

def supplement_from_wikipedia(base_dir, store):
    wiki_rows = _extract_wiki_amd_rows(base_dir)
    updated_cnt = 0
    for w in wiki_rows:
        k = norm_key(w["name"])
        if not k:
            continue
        p1, p2, parsed_lanes = unpack_pcie_safe(w.get("pcie_raw"))
        lane_val = parsed_lanes or (str(w["lane_num"]) if w["lane_num"] > 0 else None)
        if k in store:
            target = store[k]
            had_no_lanes = not target.get("pcie_lanes")
            supp = new_item(
                type="CPU",
                brand="AMD",
                name=target["name"],
                source_wikipedia=True,
                socket=str(w.get("socket") or "").strip() or None,
                tdp=clean_unit_str(w.get("tdp")),
                codename=str(w.get("code") or "").strip() or None,
                l3_cache=clean_unit_str(w.get("l3")),
                pcie=p1,
                pcie2=p2
            )
            merge_item(store, k, supp, source="Wikipedia")
            target["source_wikipedia"] = True
            if had_no_lanes and lane_val:
                target["pcie_lanes"] = f"[{lane_val}]"
                updated_cnt += 1
        else:
            cores, p_c, e_c, lp_c, layout = parse_core_topology(w.get("cores_raw"), None)
            if not cores and not lane_val:
                continue
            arch = parse_amd_arch(w.get("code"), None, w.get("code"))
            die1, die2 = parse_amd_die_topology(w["name"], cores, w.get("code"), w.get("socket"))
            supp_new = new_item(
                type="CPU",
                brand="AMD",
                name=w["name"],
                platform=classify_platform(w["name"], w["name"], ""),
                source_wikipedia=True,
                architecture=arch,
                isa="x86-64",
                codename=str(w.get("code") or "").strip() or None,
                die_layout=die1,
                die_layout2=die2,
                cores=cores,
                p_cores=p_c,
                e_cores=e_c,
                lp_cores=lp_c,
                core_layout=layout,
                l3_cache=clean_unit_str(w.get("l3")),
                socket=str(w.get("socket") or "").strip() or None,
                pcie=p1,
                pcie2=p2,
                pcie_lanes=f"[{lane_val}]" if lane_val else None,
                tdp=clean_unit_str(w.get("tdp"))
            )
            merge_item(store, k, supp_new, source="Wikipedia")
            updated_cnt += 1
    print(f"✓ 已透過 Wikipedia 動態補全 {updated_cnt} 筆 AMD 規格與 [PCIe 通道數]")
# ==================== [2/3] fetch_cpu_amd.py 結束 ====================


# ==================== [3/3] fetch_cpu_amd.py: 執行順序編排與快取匯出 ====================
def run_fetch_amd():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    store = load_github_amd_cpus(base_dir)
    supplement_from_wikipedia(base_dir, store)
    out_list = [{col: it.get(col) for col in SCHEMA_58} for it in store.values()]
    out_path = os.path.join(base_dir, "cache_cpu_amd.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out_list, f, ensure_ascii=False, indent=2)
    print(f"=== cache_cpu_amd.json SCHEMA_58 合成完成：{len(out_list)} 筆 ===")

if __name__ == "__main__":
    run_fetch_amd()
# ==================== [3/3] fetch_cpu_amd.py 結束 ====================

