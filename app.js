// ==================== [1/4] 全域狀態與三視窗滾輪 (3-Slot Dial) 核心引擎 ====================
let ALL_DATA = [], FILTERED = [], SHOWN = 36, SELECTED = [], ACTIVE_DIAL = null;
const state = { q: "", sort: "name", dir: 1, type: new Set(), brand: new Set(), plat: new Set(), src: new Set(), ram: new Set(), socket: new Set(), igpu: new Set(), isa: new Set() };
const fmtScore = v => { if (!v) return "-"; const s = String(v).trim(); const n = Number(s.replace(/[()]/g, "")); return n > 0 ? (s.startsWith("(") ? `(${n.toLocaleString()})` : n.toLocaleString()) : "-"; };
const numVal = s => { const m = String(s || "").match(/\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : 0; };
const cacheMB = s => { const v = numVal(s); return /kb/i.test(s || "") ? v / 1024 : (/gb/i.test(s || "") ? v * 1024 : v); };
const estBW = d => { const t = numVal(d.ai_q4_8b); return t > 0 ? t * 6 / (d.type === "GPU" ? 0.8 : 0.65) : 0; };
const brandColor = b => ({ AMD: "var(--amd)", NVIDIA: "var(--nv)", Intel: "var(--intel)", Apple: "var(--apple)" }[b] || "var(--pri)");

class DialWheel {
  constructor(el, items, opts = {}) {
    if (!el) return;
    this.el = el; this.items = items; this.multi = !!opts.multi; this.selected = opts.selected || new Set();
    this.idx = opts.idx || 0; this.onChange = opts.onChange || (() => {});
    this.dragX = 0; this.startX = 0; this.dragging = false; this.wheelAcc = 0;
    const lbl = this.el.closest(".dial-group")?.querySelector(".dial-label, label, span");
    if (lbl) { this.lblEl = lbl; this.baseTitle = lbl.textContent.replace(/\s*\(\d+\)$/, "").trim(); }
    this.bind(); this.render();
  }
  step(delta) {
    const n = this.items.length; this.idx = (this.idx + delta % n + n) % n;
    if (!this.multi) this.onChange(this.items[this.idx], this.selected);
    else if (this.selected.size <= 1) {
      this.selected.clear(); const cur = this.items[this.idx];
      if (cur.val !== "ALL") this.selected.add(cur.val);
      this.onChange(cur, this.selected);
    }
    this.render();
  }
  bind() {
    const group = this.el.closest(".dial-group") || this.el;
    this.el.addEventListener("wheel", e => { e.preventDefault(); this.wheelAcc += e.deltaY; if (Math.abs(this.wheelAcc) >= 28) { this.step(this.wheelAcc > 0 ? 1 : -1); this.wheelAcc = 0; } }, { passive: false });
    group.addEventListener("pointerdown", e => { this.dragging = true; this.startX = e.clientX; this.dragX = 0; });
    window.addEventListener("pointermove", e => { if (this.dragging) this.dragX = e.clientX - this.startX; });
    window.addEventListener("pointerup", e => {
      if (!this.dragging) return; this.dragging = false;
      if (Math.abs(this.dragX) > 12) { this.step(this.dragX < 0 ? 1 : -1); return; }
      const slot = e.target.closest(".dial-slot");
      if (slot && slot.dataset.pos === "prev") this.step(-1);
      else if (slot && slot.dataset.pos === "next") this.step(1);
      else openDialPopover(this);
    });
  }
  render() {
    if (!this.el) return;
    if (this.multi && this.selected.size >= this.items.length - 1) { this.selected.clear(); this.idx = 0; }
    if (this.lblEl && this.multi) this.lblEl.textContent = this.selected.size > 0 ? `${this.baseTitle} (${this.selected.size})` : this.baseTitle;
    const n = this.items.length, p = this.items[(this.idx - 1 + n) % n], c = this.items[this.idx], nx = this.items[(this.idx + 1) % n];
    const dot = it => it.color ? `<span class="dot" style="background:${it.color}"></span>` : "";
    const curItem = (this.multi && this.selected.size > 0) ? (this.items.find(x => this.selected.has(x.val)) || c) : c;
    const extra = (this.multi && this.selected.size > 1) ? `<span class="multi-dot"></span>` : "";
    this.el.innerHTML = `<div class="dial-slot side" data-pos="prev">${dot(p)}${p.label}</div><div class="dial-slot center" data-pos="center">${dot(curItem)}${curItem.label}${extra}</div><div class="dial-slot side" data-pos="next">${dot(nx)}${nx.label}</div>`;
  }
}
// ==================== [1/4] 三視窗滾輪引擎結束 ====================

// ==================== [2/4] 毛玻璃多選浮層與滾輪實例化 ====================
const popEl = document.getElementById("dialPopover");
function openDialPopover(dial, forceKeep = false) {
  if (!popEl || !dial) return;
  if (!forceKeep && ACTIVE_DIAL === dial && popEl.classList.contains("open")) { popEl.classList.remove("open"); return; }
  ACTIVE_DIAL = dial;
  const r = dial.el.getBoundingClientRect();
  popEl.style.left = `${Math.min(window.innerWidth - 350, Math.max(10, r.left))}px`;
  popEl.style.top = `${r.bottom + 6}px`;
  const chipHtml = (it, i) => {
    const act = dial.multi ? (it.val === "ALL" ? dial.selected.size === 0 : dial.selected.has(it.val)) : dial.idx === i;
    const dot = it.color ? `<span class="dot" style="background:${it.color}"></span>` : "";
    return `<button type="button" class="pop-chip ${act ? "active" : ""}" data-i="${i}">${dot}${it.full || it.label}</button>`;
  };
  if (dial.el.id === "socketDial") {
    const intelCol = dial.items.map((it, i) => it.grp === "Intel" ? chipHtml(it, i) : "").join("");
    const amdCol = dial.items.map((it, i) => it.grp === "AMD" ? chipHtml(it, i) : "").join("");
    popEl.innerHTML = `<div style="width:100%">${chipHtml(dial.items[0], 0)}</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;width:100%;margin-top:2px"><div style="display:flex;flex-direction:column;gap:5px"><span style="font-size:.7rem;color:var(--intel);font-weight:700">Intel (新 → 舊)</span>${intelCol}</div><div style="display:flex;flex-direction:column;gap:5px"><span style="font-size:.7rem;color:var(--amd);font-weight:700">AMD (新 → 舊)</span>${amdCol}</div></div>`;
  } else popEl.innerHTML = dial.items.map((it, i) => chipHtml(it, i)).join("");
  popEl.querySelectorAll(".pop-chip").forEach(btn => btn.onclick = e => {
    e.stopPropagation();
    const i = Number(btn.dataset.i), it = dial.items[i];
    if (!dial.multi) { dial.idx = i; dial.onChange(it); dial.render(); popEl.classList.remove("open"); return; }
    if (it.val === "ALL") { dial.selected.clear(); dial.idx = 0; }
    else {
      dial.selected.has(it.val) ? dial.selected.delete(it.val) : dial.selected.add(it.val);
      if (dial.selected.size >= dial.items.length - 1) { dial.selected.clear(); dial.idx = 0; }
      else dial.idx = dial.selected.size ? dial.items.findIndex(x => dial.selected.has(x.val)) : 0;
    }
    dial.render(); dial.onChange(it, dial.selected); openDialPopover(dial, true);
  });
  popEl.classList.add("open");
}
document.addEventListener("click", e => { if (popEl && !e.target.closest(".dial-group") && !e.target.closest("#dialPopover")) popEl.classList.remove("open"); });

const SORT_ITEMS = [
  { val: "name", label: "型號名稱" }, { val: "cpu", label: "CPU 分數" }, { val: "gpu", label: "GPU 分數" }, { val: "cores", label: "核心數" }, { val: "threads", label: "執行緒數" },
  { val: "boost", label: "最高時脈" }, { val: "l3", label: "L3 快取" }, { val: "vram", label: "顯存 / 記憶體容量" }, { val: "memspeed", label: "記憶體速率 (MT/s)" }, { val: "bw", label: "記憶體頻寬 (GB/s)" },
  { val: "tdp", label: "TDP 功耗" }, { val: "ai8", label: "AI 8B Q4 (t/s)" }, { val: "ai14", label: "AI 14B Q4 (t/s)" }, { val: "ai32", label: "AI 32B Q4 (t/s)" }, { val: "ai70", label: "AI 70B Q4 (t/s)" }
];
const sortDial = new DialWheel(document.getElementById("sortDial"), SORT_ITEMS, { onChange: it => { state.sort = it.val; state.dir = it.val === "name" ? 1 : -1; syncSortBubble(false); applyFilter(); } });
const filterDials = [
  new DialWheel(document.getElementById("typeDial"), [{ val: "ALL", label: "All" }, { val: "CPU", label: "CPU" }, { val: "GPU", label: "GPU" }], { multi: true, selected: state.type, onChange: applyFilter }),
  new DialWheel(document.getElementById("brandDial"), [{ val: "ALL", label: "All" }, { val: "AMD", label: "AMD", color: "var(--amd)" }, { val: "NVIDIA", label: "NVIDIA", color: "var(--nv)" }, { val: "Intel", label: "Intel", color: "var(--intel)" }, { val: "Apple", label: "Apple", color: "var(--apple)" }], { multi: true, selected: state.brand, onChange: applyFilter }),
  new DialWheel(document.getElementById("platDial"), [{ val: "ALL", label: "All" }, { val: "個人", label: "個人" }, { val: "移動", label: "移動" }, { val: "伺服器", label: "伺服器及工作站" }], { multi: true, selected: state.plat, onChange: applyFilter }),
  new DialWheel(document.getElementById("srcDial"), [{ val: "ALL", label: "All" }, { val: "GitHub", label: "GitHub" }, { val: "Wikipedia", label: "Wikipedia" }, { val: "PassMark", label: "PassMark" }], { multi: true, selected: state.src, onChange: applyFilter }),
  new DialWheel(document.getElementById("ramDial"), [{ val: "ALL", label: "All" }, { val: "DDR5", label: "DDR5" }, { val: "DDR4", label: "DDR4" }, { val: "DDR3", label: "DDR3" }, { val: "DDR2", label: "DDR2" }, { val: "LPDDR5", label: "LPDDR5" }, { val: "GDDR7", label: "GDDR7" }, { val: "GDDR6", label: "GDDR6" }, { val: "HBM", label: "HBM" }, { val: "UNIFIED", label: "Unified" }], { multi: true, selected: state.ram, onChange: applyFilter }),
  new DialWheel(document.getElementById("socketDial"), [{ val: "ALL", label: "All" }, { val: "1851", label: "LGA1851", grp: "Intel", color: "var(--intel)" }, { val: "1700", label: "LGA1700", grp: "Intel", color: "var(--intel)" }, { val: "1200", label: "LGA1200", grp: "Intel", color: "var(--intel)" }, { val: "1151", label: "LGA1151", grp: "Intel", color: "var(--intel)" }, { val: "775", label: "LGA775", grp: "Intel", color: "var(--intel)" }, { val: "4677", label: "LGA4677", grp: "Intel", color: "var(--intel)" }, { val: "AM5", label: "AM5", grp: "AMD", color: "var(--amd)" }, { val: "AM4", label: "AM4", grp: "AMD", color: "var(--amd)" }, { val: "AM3", label: "AM3/AM3+", grp: "AMD", color: "var(--amd)" }, { val: "SP5", label: "SP5", grp: "AMD", color: "var(--amd)" }, { val: "STR5", label: "sTR5", grp: "AMD", color: "var(--amd)" }], { multi: true, selected: state.socket, onChange: applyFilter }),
  new DialWheel(document.getElementById("igpuDial"), [{ val: "ALL", label: "All" }, { val: "YES", label: "有內顯" }, { val: "NO", label: "無內顯" }], { multi: true, selected: state.igpu, onChange: applyFilter }),
  new DialWheel(document.getElementById("isaDial"), [{ val: "ALL", label: "All" }, { val: "x86-64", label: "x86-64" }, { val: "ARM64", label: "ARM64" }, { val: "x86-32", label: "x86-32" }, { val: "GPU", label: "GPU" }], { multi: true, selected: state.isa, onChange: applyFilter })
];
// ==================== [2/4] 滾輪實例化結束 ====================

// ==================== [3/4] 多維度過濾排序與硬體卡片渲染 ====================
const fmtAiChip = v => { if (!v || v === "-") return "-"; const s = String(v).trim(); return s.startsWith("(") ? `(${s.slice(1).split(" ")[0]})` : s.split(" ")[0]; };
function inferMemTokens(d) {
  if (d.memory_type) return d.memory_type.toUpperCase().split(/[^A-Z0-9]+/).filter(Boolean);
  if (d.brand === "Apple") return ["UNIFIED"];
  if (d.type !== "CPU") return [];
  const sk = (d.socket || "").toUpperCase(), spd = numVal(d.max_memory_speed);
  if (sk.includes("AM5") || sk.includes("1851") || sk.includes("SP5") || sk.includes("STR5")) return ["DDR5"];
  if (sk.includes("1700")) return ["DDR5", "DDR4"];
  if (sk.includes("FP7") || sk.includes("FP8")) return ["DDR5", "LPDDR5"];
  if (sk.includes("AM4") || sk.includes("1200") || sk.includes("1151") || sk.includes("FM2") || sk.includes("FP4")) return ["DDR4"];
  if (sk.includes("AM3") || sk.includes("1150") || sk.includes("1155") || sk.includes("1156")) return ["DDR3"];
  if (sk.includes("775") || sk.includes("AM2")) return ["DDR3", "DDR2"];
  if (spd >= 4800) return ["DDR5"];
  if (spd >= 2133 && spd < 4800) return ["DDR4"];
  if (spd >= 800 && spd < 2133) return ["DDR3"];
  return [];
}
function getIsaTag(d) {
  if (d.type === "GPU") return "GPU";
  const b = `${d.brand || ""} ${d.name || ""} ${d.architecture || ""}`.toLowerCase();
  if (b.includes("arm64") || b.includes("apple") || b.includes("grace") || b.includes("n1x")) return "ARM64";
  if (b.includes("x86-32")) return "x86-32";
  return "x86-64";
}
function applyFilter() {
  const q = state.q.trim().toLowerCase();
  FILTERED = ALL_DATA.filter(d => {
    if (state.type.size && !state.type.has(d.type)) return false;
    if (state.brand.size && !state.brand.has(d.brand)) return false;
    if (state.plat.size && ![...state.plat].some(x => (d.platform || "").includes(x))) return false;
    if (state.src.size && ![...state.src].some(x => (d.source || "").includes(x))) return false;
    if (state.socket.size && (d.type !== "CPU" || ![...state.socket].some(s => (d.socket || "").toUpperCase().includes(s)))) return false;
    if (state.igpu.size) {
      const hasIg = !!(d.has_igpu || d.igpu_model);
      if (d.type !== "CPU" || !state.igpu.has(hasIg ? "YES" : "NO")) return false;
    }
    if (state.isa.size && !state.isa.has(getIsaTag(d))) return false;
    if (state.ram.size) {
      const mTokens = inferMemTokens(d);
      if (![...state.ram].some(r => mTokens.some(t => t === r || (r === "LPDDR5" && t === "LPDDR5X") || (r === "GDDR6" && t === "GDDR6X") || (r === "HBM" && t.startsWith("HBM"))))) return false;
    }
    if (q && ![d.name, d.series, d.architecture, d.codename, d.socket, d.igpu_model, d.memory_type, d.module].join(" ").toLowerCase().includes(q)) return false;
    return true;
  });
  const getters = { cpu: d => numVal(d.cpu_score), gpu: d => numVal(d.gpu_score), cores: d => d.cores || 0, threads: d => d.threads || 0, boost: d => numVal(d.boost_clock), l3: d => cacheMB(d.l3_cache), vram: d => d.vram || 0, memspeed: d => numVal(d.max_memory_speed), bw: estBW, tdp: d => numVal(d.tdp), ai8: d => numVal(d.ai_q4_8b), ai14: d => numVal(d.ai_q4_14b), ai32: d => numVal(d.ai_q4_32b), ai70: d => numVal(d.ai_q4_70b) };
  FILTERED.sort((a, b) => state.sort === "name" ? state.dir * (a.name || "").localeCompare(b.name || "") : (state.dir === -1 ? getters[state.sort](b) - getters[state.sort](a) : getters[state.sort](a) - getters[state.sort](b)));
  SHOWN = 36; renderCards();
}
function cardHTML(d, idx) {
  const isSel = SELECTED.some(x => x.name === d.name);
  const coreStr = d.type === "CPU" ? `${d.cores ? d.cores + "核" : "-"}${d.threads ? " / " + d.threads + "線程" : ""}` : `${d.cores ? d.cores + " 核心" : "-"}${d.vram ? " · " + d.vram + "GB" : ""}`;
  const clkStr = [d.boost_clock, d.base_clock].filter(Boolean).join(" / ") || "-";
  const igExtra = [d.igpu_cores && `${d.igpu_cores} CUs`, d.igpu_clock].filter(Boolean).join(", ");
  const igContent = (d.has_igpu || d.igpu_model) ? `<div>${d.igpu_model || "有"}</div>${igExtra ? `<div>(${igExtra})</div>` : ""}` : `<div>無</div>`;
  const igLine = d.type === "CPU" ? `<div style="display:flex;gap:4px;font-size:.75rem;color:#94a3b8;margin-top:4px;font-weight:500;line-height:1.35"><span style="white-space:nowrap">內顯:</span><div>${igContent}</div></div>` : "";
  const cacheStr = [d.l1_cache && `L1:${d.l1_cache}`, d.l2_cache && `L2:${d.l2_cache}`, d.l3_cache && `L3:${d.l3_cache}`].filter(Boolean).join(" ");
  const memStr = [d.vram && `${d.vram}GB`, d.memory_type, d.max_memory_speed, d.bus_width].filter(Boolean).join(" ");
  const pcieStr = d.pcie ? (/pcie/i.test(d.pcie) ? d.pcie : `PCIe ${d.pcie}`) : null;
  const platTag = (d.platform || "").includes("伺服器") ? "伺服器及工作站" : (d.platform || "-");
  const tags = [d.architecture, d.codename, d.module, d.socket, pcieStr, cacheStr, memStr, d.tdp].filter(Boolean);
  return `<article class="hw-card ${isSel ? "selected" : ""}"><div><div class="card-top"><div><div class="badges"><span class="badge" style="background:${brandColor(d.brand)};color:#fff">${d.brand || "-"}</span><span class="badge">${d.type} · ${platTag}</span>${d.series ? `<span class="badge">${d.series}</span>` : ""}</div><h3 class="hw-title">${d.name}</h3></div><button class="cmp-btn ${isSel ? "active" : ""}" onclick="toggleCmp(${idx})">${isSel ? "已選" : "+ 對比"}</button></div><div class="metrics-box"><div style="min-width:0"><div class="metric-lbl">${d.type === "CPU" ? "核心數與時脈" : "核心數與顯存"}</div><div class="metric-val">${coreStr} &nbsp;${clkStr}</div>${igLine}</div><div style="text-align:left;white-space:nowrap"><div class="metric-lbl">PassMark 基準跑分</div><div class="metric-val">CPU: ${fmtScore(d.cpu_score)}\nGPU: ${fmtScore(d.gpu_score)}</div></div></div><div class="meta-tags">${tags.map(t => `<span class="meta-tag">${t}</span>`).join("")}</div></div><div class="ai-strip"><div class="ai-chip"><span class="ai-chip-name">AI 8B Q4</span><span class="ai-chip-val">${fmtAiChip(d.ai_q4_8b)}</span></div><div class="ai-chip"><span class="ai-chip-name">AI 14B Q4</span><span class="ai-chip-val" style="color:var(--ai1)">${fmtAiChip(d.ai_q4_14b)}</span></div><div class="ai-chip"><span class="ai-chip-name">AI 32B Q4</span><span class="ai-chip-val" style="color:var(--ai2)">${fmtAiChip(d.ai_q4_32b)}</span></div><div class="ai-chip"><span class="ai-chip-name">AI 70B Q4</span><span class="ai-chip-val" style="color:var(--ai3)">${fmtAiChip(d.ai_q4_70b)}</span></div></div></article>`;
}
function renderCards() {
  const slice = FILTERED.slice(0, SHOWN);
  document.getElementById("cardsGrid").innerHTML = slice.map((d, i) => cardHTML(d, i)).join("");
  const mb = document.getElementById("moreBtn");
  if (mb) mb.style.display = SHOWN < FILTERED.length ? "inline-block" : "none";
  document.getElementById("statusPill").textContent = `顯示 ${slice.length} / ${FILTERED.length} 筆 (總庫 ${ALL_DATA.length})`;
}
// ==================== [3/4] 過濾與卡片渲染結束 ====================



// ==================== [4/4] 深度對比矩陣、自動無限滾動與啟動初始化 ====================
function toggleCmp(idx) {
  const item = FILTERED[idx]; if (!item) return;
  const pos = SELECTED.findIndex(x => x.name === item.name);
  if (pos >= 0) SELECTED.splice(pos, 1);
  else if (SELECTED.length < 4) SELECTED.push(item);
  renderCards(); renderCompare();
}
function renderCompare() {
  const sec = document.getElementById("compareSection"), bar = document.getElementById("cmpChips"), tbl = document.getElementById("cmpTable");
  if (!SELECTED.length) { sec.style.display = "none"; return; }
  sec.style.display = "block";
  bar.innerHTML = SELECTED.map((s, i) => `<span class="cmp-chip">${s.name}<button onclick="SELECTED.splice(${i},1);renderCards();renderCompare()">✕</button></span>`).join("");
  const rows = [
    ["類型 / 平台", d => `${d.type} · ${(d.platform || "").includes("伺服器") ? "伺服器及工作站" : (d.platform || "-")}`],
    ["品牌 / 系列", d => `${d.brand || "-"} ${d.series || ""}`], ["架構 / 指令集", d => d.architecture || "-"], ["研發代號", d => d.codename || "-"],
    ["模組封裝", d => d.module || "-"], ["核心 / 執行緒", d => d.type === "CPU" ? `${d.cores || "-"} / ${d.threads || "-"}` : `${d.cores || "-"} 核心`],
    ["最高 / 基礎時脈", d => `${d.boost_clock || "-"} / ${d.base_clock || "-"}`], ["L1 / L2 / L3 快取", d => `${d.l1_cache || "-"} / ${d.l2_cache || "-"} / ${d.l3_cache || "-"}`],
    ["插槽 / 供電介面", d => d.socket || "-"], ["PCIe 通道", d => d.pcie || "-"], ["顯存 / 記憶體", d => `${d.vram ? d.vram + " GB " : ""}${d.memory_type || "-"}`],
    ["最高速率 / 位寬", d => `${d.max_memory_speed || "-"} / ${d.bus_width || "-"}`], ["內顯型號", d => (d.has_igpu || d.igpu_model) ? (d.igpu_model || "有") : "無"],
    ["內顯核心 / 時脈", d => (d.has_igpu || d.igpu_model) ? `${d.igpu_cores ? d.igpu_cores + " CUs" : "-"} / ${d.igpu_clock || "-"}` : "-"],
    ["TDP / 製程", d => `${d.tdp || "-"} / ${d.process || "-"}`], ["PassMark CPU / GPU", d => `${fmtScore(d.cpu_score)} / ${fmtScore(d.gpu_score)}`],
    ["AI 8B / 14B Q4", d => `${d.ai_q4_8b || "-"} / ${d.ai_q4_14b || "-"}`], ["AI 32B / 70B Q4", d => `${d.ai_q4_32b || "-"} / ${d.ai_q4_70b || "-"}`]
  ];
  tbl.innerHTML = `<thead><tr><th>規格項目</th>${SELECTED.map(s => `<th>${s.name}</th>`).join("")}</tr></thead><tbody>${rows.map(([k, fn]) => `<tr><td class="k-col">${k}</td>${SELECTED.map(s => `<td>${fn(s)}</td>`).join("")}</tr>`).join("")}</tbody>`;
}
function syncSortBubble(isReset) {
  const b = document.getElementById("sortDirBtn");
  if (!b) return;
  b.textContent = isReset ? "已重置 ↑" : (state.dir === 1 ? "升序 ↑" : "降序 ↓");
  b.classList.toggle("reset-state", !!isReset);
}
const sDirBtn = document.getElementById("sortDirBtn");
if (sDirBtn) sDirBtn.onclick = () => {
  if (state.sort === "name" && state.dir === 1) { state.dir = -1; syncSortBubble(false); }
  else if (state.dir === -1) { state.dir = 1; syncSortBubble(false); }
  else { state.sort = "name"; state.dir = 1; sortDial.idx = 0; sortDial.render(); syncSortBubble(true); }
  applyFilter();
};
const sInput = document.getElementById("searchInput");
if (sInput) sInput.oninput = e => { state.q = e.target.value; applyFilter(); };
const moreEl = document.getElementById("moreBtn");
if (moreEl) {
  moreEl.onclick = () => { SHOWN += 36; renderCards(); };
  new IntersectionObserver(entries => { if (entries[0].isIntersecting && SHOWN < FILTERED.length) { SHOWN += 36; renderCards(); } }, { rootMargin: "300px" }).observe(moreEl);
}
const clrBtn = document.getElementById("clearCmpBtn");
if (clrBtn) clrBtn.onclick = () => { SELECTED = []; renderCards(); renderCompare(); };
fetch("data.json?t=" + Date.now()).then(r => r.json()).then(data => { ALL_DATA = data; applyFilter(); }).catch(err => { document.getElementById("statusPill").textContent = "資料載入失敗: " + err.message; });
// ==================== [4/4] 初始化與自動無限滾動結束 ====================
