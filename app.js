// ==================== [1/8] 全域狀態、語意分級配色與單行工具列/卡片樣式 ====================
let ALL_DATA = [], FILTERED = [], SHOWN = 36, SELECTED = [], ACTIVE_DIAL = null;
const state = { q: "", sort: "cpu", dir: -1, type: new Set(), brand: new Set(), plat: new Set(), src: new Set(), ram: new Set(), socket: new Set(), igpu: new Set(), isa: new Set(), aiSource: new Set(), empty: new Set() };
const fmtScore = v => { if (!v) return "-"; const s = String(v).trim(); const n = Number(s.replace(/[()]/g, "")); return n > 0 ? (s.startsWith("(") ? `(${n.toLocaleString()})` : n.toLocaleString()) : "-"; };
const numVal = s => { const m = String(s || "").match(/\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : 0; };
const cacheMB = s => { const v = numVal(s); return /kb/i.test(s || "") ? v / 1024 : (/tb/i.test(s || "") ? v * 1048576 : (/gb/i.test(s || "") ? v * 1024 : v)); };
const fmtCapStr = v => { if (!v) return null; const s = String(v).trim(); return /[a-z]/i.test(s) ? s : (Number(s) >= 1024 ? `${(Number(s) / 1024).toFixed(1).replace(/\.0$/, "")}TB` : `${s}GB`); };
const estBW = d => { const t = numVal(d.ai_q4_8b); return t > 0 ? t * 5.5 / (d.type === "GPU" ? 0.8 : 0.65) : 0; };
const brandStyle = b => ({ AMD: "background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.4);color:#F87171", NVIDIA: "background:rgba(34,197,94,.15);border:1px solid rgba(34,197,94,.4);color:#4ADE80", Intel: "background:rgba(59,130,246,.15);border:1px solid rgba(59,130,246,.4);color:#60A5FA", Apple: "background:rgba(226,232,240,.15);border:1px solid rgba(226,232,240,.4);color:#F1F5F9" }[b] || "background:rgba(148,163,184,.15);border:1px solid rgba(148,163,184,.35);color:#CBD5E1");
const scoreTier = n => n <= 0 ? "color:#475569" : (n > 72000 ? "color:#F59E0B;text-shadow:0 0 10px rgba(245,158,11,.3)" : (n >= 40000 ? "color:#38BDF8" : "color:#E2E8F0"));
const scorePct = n => n <= 0 ? 0 : (n <= 72000 ? Math.round(n / 72000 * 75) : Math.min(100, 75 + Math.round((n - 72000) / 110000 * 25)));
const aiTier = n => n <= 0 ? "#475569" : (n > 60 ? "#34D399" : (n >= 10 ? "#60A5FA" : "#FB7185"));
const SB_CSS = [
  ".tnum{font-variant-numeric:tabular-nums}.clk-tag{cursor:pointer;transition:.15s}.clk-tag:hover{border-color:#38BDF8!important;color:#38BDF8!important}.clk-tag.on{border-color:#3B82F6!important;background:rgba(59,130,246,.22)!important;color:#93C5FD!important}",
  ".card-top{display:flex!important;align-items:flex-start!important;gap:6px!important;width:100%!important;overflow:hidden}.cmp-btn{flex:0 0 auto!important;white-space:nowrap!important}",
  ".badge-row-4{display:grid!important;grid-template-columns:minmax(0,.62fr) minmax(0,.78fr) minmax(0,1.25fr) minmax(0,1.35fr)!important;gap:4px!important;width:100%}",
  ".meta-tags{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:4px!important;width:100%}.badge-row-4 .badge,.meta-tags .meta-tag{display:block!important;width:100%!important;text-align:center!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;padding:3px 2px!important;font-size:clamp(9px,2.1vw,10.5px)!important;box-sizing:border-box!important}.empty-tag{opacity:.3;cursor:default}",
  ".ai-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));width:100%;overflow:hidden}.ai-chip{min-width:0;overflow:hidden;padding:6px 2px!important;text-align:center}.ai-chip-name{display:block;font-size:clamp(9px,2.4vw,11px)!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ai-chip+.ai-chip{border-left:1px solid #1e293b}",
  ".metrics-box{display:grid!important;grid-template-columns:minmax(0,1.28fr) minmax(0,1fr) minmax(0,1fr)!important;gap:8px!important;align-items:start!important}.metrics-box .metric-lbl{white-space:nowrap!important;font-size:clamp(10px,.85vw,11px)!important}.metrics-box .metric-val,.metrics-box .metric-val>div,.metrics-box .ig-line{white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;font-size:clamp(11px,.95vw,13px)!important;line-height:1.45!important}.cache-row{display:flex;justify-content:flex-start;align-items:center;gap:6px;white-space:nowrap}.cache-k{color:#64748b;width:20px;flex-shrink:0}",
  ".dial-wheel{position:relative;overflow:hidden;touch-action:pan-y;user-select:none;-webkit-user-select:none;cursor:grab;min-height:28px;height:28px;flex:1 1 auto;min-width:0;display:flex;align-items:center;justify-content:center;mask-image:linear-gradient(90deg,transparent 0%,#000 18%,#000 82%,transparent 100%);-webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 18%,#000 82%,transparent 100%)}.dial-center-frame{position:absolute;top:2px;bottom:2px;width:78%;min-width:44px;border:1px solid #3B82F6;background:rgba(59,130,246,.14);border-radius:7px;pointer-events:none}.dial-track{position:relative;width:100%;height:100%;display:flex;align-items:center;justify-content:center}.dial-item{position:absolute;white-space:nowrap;font-size:.74rem;font-weight:600;display:inline-flex;align-items:center;gap:4px;will-change:transform,opacity;padding:2px 4px}",
  ".sb-top-row{display:flex!important;flex-wrap:nowrap!important;align-items:center!important;gap:5px!important;width:100%}.sb-search-wrap{position:relative;flex:1 1 auto!important;min-width:0!important;display:flex;align-items:center}.sb-search-wrap #searchInput{width:100%!important;min-width:0!important}.sb-top-row .dial-group{flex:0 0 112px!important;width:112px!important;min-width:0!important;max-width:112px!important;padding:3px 6px!important;gap:3px!important;display:flex!important;align-items:center!important}.sb-top-row .dial-group .dial-center-frame{min-width:0!important;width:94%!important}.sb-top-row #sortDirBtn,#mobileFilterToggle{flex:0 0 auto!important;white-space:nowrap!important}#mobileFilterToggle{display:none}",
  "@media(min-width:769px){.sb-drawer-grid{display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr))!important;gap:6px!important;align-items:stretch!important}.sb-drawer-grid .dial-group{display:flex!important;align-items:center!important;gap:4px!important;padding:4px 8px!important;height:38px!important;box-sizing:border-box!important;overflow:hidden!important}.sb-drawer-grid .dial-label,.sb-drawer-grid .dial-group>span:first-child{width:auto!important;min-width:42px!important;flex:0 0 auto!important;text-align:left!important;white-space:nowrap!important}}",
  "@media(max-width:768px){.sb-sticky-bar{position:sticky;top:0;z-index:40;transition:transform .25s ease;backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}.toolbar-hidden{transform:translateY(-105%)}.sb-search-wrap #searchInput{padding-right:24px!important;font-size:16px!important}.sb-search-wrap #clearFilterBtn{position:absolute;right:4px;padding:2px 5px!important;font-size:.7rem!important;border-radius:6px!important}.sb-top-row .dial-group{flex:0 0 64px!important;width:64px!important;min-width:0!important;max-width:64px!important;padding:2px 2px!important}.sb-top-row .dial-wheel{mask-image:none!important;-webkit-mask-image:none!important}.sb-top-row .dial-label,.sb-top-row .dial-group>span:first-child{display:none!important}.sb-top-row #sortDirBtn{padding:6px 5px!important;font-size:.72rem!important}#mobileFilterToggle{display:inline-flex;align-items:center;gap:3px;padding:6px 6px;border-radius:10px;font-size:.72rem;font-weight:600;background:rgba(30,41,59,.9);border:1px solid rgba(148,163,184,.3);color:#E2E8F0}#mobileFilterToggle.has-active{border-color:#3B82F6;background:rgba(59,130,246,.22);color:#93C5FD}.sb-drawer-closed{display:none!important}.sb-drawer-open{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:6px!important;padding-top:6px}.sb-drawer-open .dial-group{flex-direction:column!important;align-items:center!important;justify-content:center!important;min-height:54px!important;padding:5px 4px!important;gap:2px!important;min-width:0!important;overflow:hidden!important}.sb-drawer-open .dial-wheel{width:100%!important;height:28px!important;min-height:28px!important;flex:none!important}.sb-drawer-open .dial-center-frame{width:88%!important}.sb-drawer-open .dial-label,.sb-drawer-open .dial-group>span:first-child{font-size:.68rem!important;line-height:1.1!important;margin:0!important;text-align:center!important}#compareDock.expanded{left:8px!important;right:8px!important;width:auto!important;max-width:calc(100vw - 16px)!important}}"
];
document.head.insertAdjacentHTML("beforeend", `<style>${SB_CSS.join("")}</style>`);
window.addEventListener("DOMContentLoaded", () => {
  const inp = document.getElementById("searchInput"), drawer = document.getElementById("typeDial")?.closest(".dial-group")?.parentElement;
  const bar = inp?.closest("header,.top-toolbar,.controls-wrap") || drawer?.parentElement, topRow = inp?.parentElement;
  if (!inp || !drawer || !bar || !topRow) return;
  bar.classList.add("sb-sticky-bar"); topRow.classList.add("sb-top-row"); drawer.classList.add("sb-drawer-grid", "sb-drawer-closed");
  const wrap = document.createElement("div"); wrap.className = "sb-search-wrap"; inp.parentNode.insertBefore(wrap, inp); wrap.appendChild(inp);
  const sortGrp = document.getElementById("sortDial")?.closest(".dial-group"), sortBtn = document.getElementById("sortDirBtn");
  if (sortGrp && sortGrp.parentElement !== topRow) topRow.appendChild(sortGrp);
  if (sortBtn && sortBtn.parentElement !== topRow) topRow.appendChild(sortBtn);
  const btn = document.createElement("button"); btn.type = "button"; btn.id = "mobileFilterToggle"; btn.innerHTML = "⚙ 篩選";
  btn.onclick = () => { const closed = drawer.classList.toggle("sb-drawer-closed"); drawer.classList.toggle("sb-drawer-open", !closed); btn.innerHTML = closed ? (btn.dataset.badge || "⚙ 篩選") : "▲ 收起"; filterDials.forEach(d => d.render()); };
  topRow.appendChild(btn);
  let lastY = window.scrollY;
  window.addEventListener("scroll", () => {
    if (window.innerWidth > 768) return;
    const y = window.scrollY;
if (y > 80 && y > lastY + 12 && drawer.classList.contains("sb-drawer-closed")) bar.classList.add("toolbar-hidden");
else if (y < lastY - 8 || y <= 30) bar.classList.remove("toolbar-hidden");
lastY = y;
}, { passive: true });
});
// ==================== [1/8] 全域狀態與工具列樣式結束 ====================



// ==================== [2/8] 1:1 跟手連續滑動、展開自動渲染與動態寬度滾輪引擎 ====================
class DialWheel {
constructor(el, items, opts = {}) {
if (!el) return;
this.el = el; this.items = items; this.multi = !!opts.multi; this.selected = opts.selected || new Set(); this.userEmpty = false;
this.idx = opts.idx || 0; this.onChange = opts.onChange || (() => {}); this.pos = this.idx; this.dragging = false; this.moved = false; this.raf = null;
const lbl = this.el.closest(".dial-group")?.querySelector(".dial-label, label, span");
if (lbl) { this.lblEl = lbl; this.baseTitle = lbl.textContent.replace(/\s*\d+$/, "").trim(); }
this.bind(); this.render();
window.addEventListener("resize", () => this.renderFrames());
}
setEmpty(flag) { this.userEmpty = flag; if (this.el?.id) flag ? state.empty.add(this.el.id) : state.empty.delete(this.el.id); }
getStep() { return Math.max(52, Math.round((this.el?.clientWidth || 100) * 0.54)); }
isAllSelected() { return this.multi && !this.userEmpty && (this.selected.size === 0 || this.selected.size >= this.items.length - 1); }
commitIndex(targetIdx) {
const n = this.items.length; this.idx = ((Math.round(targetIdx) % n) + n) % n;
if (!this.multi) this.onChange(this.items[this.idx], this.selected);
else if (this.selected.size <= 1) { this.selected.clear(); this.setEmpty(false); const cur = this.items[this.idx]; if (cur.val !== "ALL") this.selected.add(cur.val); this.onChange(cur, this.selected); }
const btn = document.getElementById("mobileFilterToggle"), drawer = document.getElementById("typeDial")?.closest(".dial-group")?.parentElement;
if (btn) { const tot = [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource].reduce((a, s) => a + s.size, 0) + state.empty.size; btn.dataset.badge = tot > 0 ? ⚙ 篩選 (${tot}) : "⚙ 篩選"; btn.classList.toggle("has-active", tot > 0); if (drawer?.classList.contains("sb-drawer-closed")) btn.innerHTML = btn.dataset.badge; }
}
animateTo(targetPos) {
cancelAnimationFrame(this.raf);
const tick = () => { const d = targetPos - this.pos; if (Math.abs(d) < 0.005) { this.pos = targetPos; this.renderFrames(); this.commitIndex(this.pos); return; } this.pos += d * 0.22; this.renderFrames(); this.raf = requestAnimationFrame(tick); };
this.raf = requestAnimationFrame(tick);
}
bind() {
const g = this.el.closest(".dial-group") || this.el; let sx = 0, lx = 0, lt = 0, vel = 0;
g.addEventListener("pointerdown", e => { cancelAnimationFrame(this.raf); this.dragging = true; this.moved = false; sx = lx = e.clientX; lt = performance.now(); vel = 0; });
window.addEventListener("pointermove", e => { if (!this.dragging) return; const now = performance.now(), dx = e.clientX - lx, dt = Math.max(1, now - lt), st = this.getStep(); if (Math.abs(e.clientX - sx) > 6) this.moved = true; this.pos -= dx / st; vel = (dx / dt) / st; lx = e.clientX; lt = now; this.renderFrames(); });
window.addEventListener("pointerup", e => { if (!this.dragging) return; this.dragging = false; if (!this.moved) { const it = e.target?.closest?.(".dial-item"); if (it && it.dataset.offset !== "0") this.animateTo(Math.round(this.pos) + Number(it.dataset.offset)); else openDialPopover(this); return; } this.animateTo(Math.round(this.pos + Math.max(-2.5, Math.min(2.5, -vel * 140)))); });
window.addEventListener("pointercancel", () => { if (this.dragging) { this.dragging = false; this.animateTo(Math.round(this.pos)); } });
}
render() {
if (this.multi && this.selected.size >= this.items.length - 1) { this.selected.clear(); this.setEmpty(false); this.idx = 0; }
this.pos = this.idx;
if (this.lblEl && this.multi) this.lblEl.textContent = this.selected.size > 0 ? ${this.baseTitle} (${this.selected.size}) : (this.userEmpty ? ${this.baseTitle} (0) : this.baseTitle);
this.renderFrames();
}
renderFrames() {
if (!this.el) return;
if (this.userEmpty) { this.el.innerHTML = <div class="dial-center-frame"></div><div class="dial-track"><div class="dial-item" data-offset="0" style="opacity:.45;color:#94A3B8">-</div></div>; return; }
const n = this.items.length, cIdx = Math.round(this.pos), frac = this.pos - cIdx, st = this.getStep(); let html = <div class="dial-center-frame"></div><div class="dial-track">;
for (let o = -2; o <= 2; o++) {
const it = this.items[(((cIdx + o) % n) + n) % n], dist = o - frac, absD = Math.abs(dist), isC = absD < 0.35;
const dot = it.color ? <span class="dot" style="background:${it.color}"></span> : "", extra = (this.multi && this.selected.size > 1 && isC) ? <span class="multi-dot"></span> : "";
const op = isC ? 1 : Math.max(0, 0.22 - absD * 0.14);
html += <div class="dial-item" data-offset="${o}" style="transform:translate3d(${(dist * st).toFixed(1)}px,0,0) scale(${Math.max(0.75, 1 - absD * 0.16).toFixed(3)});opacity:${op.toFixed(2)};color:${isC ? "#F8FAFC" : "#64748b"}">${dot}${it.label}${extra}</div>;
}
this.el.innerHTML = html + </div>;
}
}
// ==================== [2/8] 1:1 跟手滾輪引擎結束 ====================



// ==================== [3/8] 毛玻璃多選浮層與開源來源滾輪實例化 ====================
const popEl = document.getElementById("dialPopover");
function openDialPopover(dial, forceKeep = false) {
if (!popEl || !dial) return;
if (!forceKeep && ACTIVE_DIAL === dial && popEl.classList.contains("open")) { popEl.classList.remove("open"); return; }
ACTIVE_DIAL = dial;
const r = dial.el.getBoundingClientRect(), isSort = dial.el.id === "sortDial", boxW = Math.min(window.innerWidth - 16, isSort ? 390 : 340);
popEl.style.width = ${boxW}px; popEl.style.maxWidth = "calc(100vw - 16px)"; popEl.style.boxSizing = "border-box";
popEl.style.left = ${Math.min(window.innerWidth - boxW - 8, Math.max(8, isSort ? r.right - boxW + 60 : r.left))}px; popEl.style.top = ${r.bottom + 6}px;
const allOn = dial.multi && !dial.userEmpty && (dial.selected.size === 0 || dial.selected.size >= dial.items.length - 1);
const chipHtml = (it, i, compact = false) => {
const act = dial.multi ? (it.val === "ALL" ? allOn : (allOn || dial.selected.has(it.val))) : dial.idx === i, dot = it.color ? <span class="dot" style="background:${it.color}"></span> : "";
const st = compact ? "width:100%;justify-content:center;padding:6px 4px;font-size:.75rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis" : "";
return <button type="button" class="pop-chip ${act ? "active" : ""}" style="${st}" data-i="${i}">${dot}${it.full || it.label}</button>;
};
if (isSort) {
const col = (g, title, c) => <div style="display:flex;flex-direction:column;gap:5px;min-width:0"><span style="font-size:.7rem;color:${c};font-weight:700;text-align:center">${title}</span>${dial.items.map((it, i) => it.grp === g ? chipHtml(it, i, true) : "").join("")}</div>;
popEl.innerHTML = <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;width:100%">${col("CPU", "CPU 相關", "var(--intel)")}${col("GPU", "GPU 相關", "var(--nv)")}${col("AI", "AI 相關", "#34D399")}</div>;
} else if (dial.el.id === "socketDial") {
const col = (g, title, c) => <div style="display:flex;flex-direction:column;gap:5px;min-width:0"><span style="font-size:.7rem;color:${c};font-weight:700">${title}</span>${dial.items.map((it, i) => it.grp === g ? chipHtml(it, i, true) : "").join("")}</div>;
popEl.innerHTML = <div style="width:100%">${chipHtml(dial.items[0], 0)}</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%;margin-top:2px">${col("Intel", "Intel (新 → 舊)", "var(--intel)")}${col("AMD", "AMD (新 → 舊)", "var(--amd)")}</div>;
} else popEl.innerHTML = dial.items.map((it, i) => chipHtml(it, i)).join("");
popEl.querySelectorAll(".pop-chip").forEach(btn => btn.onclick = e => {
e.stopPropagation(); const i = Number(btn.dataset.i), it = dial.items[i], wasAll = !dial.userEmpty && (dial.selected.size === 0 || dial.selected.size >= dial.items.length - 1);
if (!dial.multi) { dial.idx = i; dial.onChange(it); dial.render(); popEl.classList.remove("open"); return; }
if (it.val === "ALL") { dial.selected.clear(); dial.setEmpty(false); dial.idx = 0; }
else { if (wasAll) dial.items.forEach(x => { if (x.val !== "ALL") dial.selected.add(x.val); }); dial.selected.has(it.val) ? dial.selected.delete(it.val) : dial.selected.add(it.val); if (dial.selected.size >= dial.items.length - 1) { dial.selected.clear(); dial.setEmpty(false); dial.idx = 0; } else if (dial.selected.size === 0) { dial.setEmpty(true); dial.idx = 0; } else { dial.setEmpty(false); dial.idx = dial.items.findIndex(x => dial.selected.has(x.val)); } }
dial.render(); dial.onChange(it, dial.selected); openDialPopover(dial, true);
});
popEl.classList.add("open");
}
document.addEventListener("click", e => { if (popEl && !e.target.closest(".dial-group") && !e.target.closest("#dialPopover")) popEl.classList.remove("open"); });
const SORT_ITEMS = [
{ val: "name", label: "型號名稱", grp: "CPU" }, { val: "cpu", label: "CPU 多核", grp: "CPU" }, { val: "cores", label: "核心數", grp: "CPU" }, { val: "threads", label: "執行緒數", grp: "CPU" }, { val: "boost", label: "最高時脈", grp: "CPU" }, { val: "l3", label: "L3 快取", grp: "CPU" }, { val: "tdp", label: "TDP 功耗", grp: "CPU" },
{ val: "gpu", label: "GPU 分數", grp: "GPU" }, { val: "vram", label: "顯存 / 記憶體", grp: "GPU" }, { val: "memspeed", label: "記憶體速率", grp: "GPU" }, { val: "bw", label: "記憶體頻寬", grp: "GPU" },
{ val: "ai8", label: "Q3.5 9B", grp: "AI" }, { val: "ai70", label: "Q4 35BA3B", grp: "AI" }, { val: "ai32", label: "G 26B A4B", grp: "AI" }, { val: "ai14", label: "G 31B", grp: "AI" }, { val: "npu", label: "AI TOPS", grp: "AI" }
];
const sortDial = new DialWheel(document.getElementById("sortDial"), SORT_ITEMS, { idx: 1, onChange: it => { state.sort = it.val; state.dir = it.val === "name" ? 1 : -1; syncSortBubble(false); applyFilter(); } });
const filterDials = [
new DialWheel(document.getElementById("typeDial"), [{ val: "ALL", label: "All" }, { val: "CPU", label: "CPU" }, { val: "GPU", label: "GPU" }], { multi: true, selected: state.type, onChange: applyFilter }),
new DialWheel(document.getElementById("brandDial"), [{ val: "ALL", label: "All" }, { val: "AMD", label: "AMD", color: "var(--amd)" }, { val: "NVIDIA", label: "NVIDIA", color: "var(--nv)" }, { val: "Intel", label: "Intel", color: "var(--intel)" }, { val: "Apple", label: "Apple", color: "var(--apple)" }], { multi: true, selected: state.brand, onChange: applyFilter }),
new DialWheel(document.getElementById("platDial"), [{ val: "ALL", label: "All" }, { val: "個人", label: "個人" }, { val: "移動", label: "移動" }, { val: "伺服器", label: "伺服器及工作站" }], { multi: true, selected: state.plat, onChange: applyFilter }),
new DialWheel(document.getElementById("srcDial"), [{ val: "ALL", label: "All" }, { val: "source_github", label: "GitHub" }, { val: "source_wikipedia", label: "Wikipedia" }, { val: "source_openbenchmarking", label: "OpenBench" }, { val: "source_blender", label: "Blender" }], { multi: true, selected: state.src, onChange: applyFilter }),
new DialWheel(document.getElementById("ramDial"), [{ val: "ALL", label: "All" }, { val: "DDR5", label: "DDR5" }, { val: "DDR4", label: "DDR4" }, { val: "DDR3", label: "DDR3" }, { val: "LPDDR5", label: "LPDDR5" }, { val: "GDDR7", label: "GDDR7" }, { val: "GDDR6", label: "GDDR6" }, { val: "HBM", label: "HBM" }, { val: "UNIFIED", label: "Unified" }], { multi: true, selected: state.ram, onChange: applyFilter }),
new DialWheel(document.getElementById("socketDial"), [{ val: "ALL", label: "All" }, { val: "1851", label: "LGA1851", grp: "Intel", color: "var(--intel)" }, { val: "1700", label: "LGA1700", grp: "Intel", color: "var(--intel)" }, { val: "1200", label: "LGA1200", grp: "Intel", color: "var(--intel)" }, { val: "1151", label: "LGA1151", grp: "Intel", color: "var(--intel)" }, { val: "4677", label: "LGA4677", grp: "Intel", color: "var(--intel)" }, { val: "AM5", label: "AM5", grp: "AMD", color: "var(--amd)" }, { val: "AM4", label: "AM4", grp: "AMD", color: "var(--amd)" }, { val: "SP5", label: "SP5", grp: "AMD", color: "var(--amd)" }, { val: "STR5", label: "sTR5", grp: "AMD", color: "var(--amd)" }], { multi: true, selected: state.socket, onChange: applyFilter }),
new DialWheel(document.getElementById("igpuDial"), [{ val: "ALL", label: "All" }, { val: "YES", label: "有內顯" }, { val: "NO", label: "無內顯" }], { multi: true, selected: state.igpu, onChange: applyFilter }),
new DialWheel(document.getElementById("isaDial"), [{ val: "ALL", label: "All" }, { val: "x86-64", label: "x86-64" }, { val: "ARM64", label: "ARM64" }, { val: "GPU", label: "GPU" }], { multi: true, selected: state.isa, onChange: applyFilter }),
new DialWheel(document.getElementById("aiSourceDial"), [{ val: "ALL", label: "All" }, { val: "github_json", label: "GH JSON" }, { val: "openbenchmarking", label: "OpenBench" }, { val: "github_docs", label: "GH Docs" }, { val: "github_issues", label: "GH Issues" }], { multi: true, selected: state.aiSource, onChange: applyFilter })
];
// ==================== [3/8] 毛玻璃多選浮層與滾輪實例化結束 ====================



// ==================== [4/8] 複合條件過濾與點擊標籤篩選引擎 (SCHEMA_58) ====================
const memTokens = d => [d.memory_type, d.memory_type2].filter(Boolean).join(" ").toUpperCase().split(/[^A-Z0-9]+/).filter(Boolean);
const getIsaTag = d => d.isa || (d.type === "GPU" ? "GPU" : "x86-64");
function toggleTagFilter(raw) {
const tok = String(raw || "").replace(/[®™()]/g, "").trim(), inp = document.getElementById("searchInput"); if (!tok || !inp) return;
const parts = state.q.split(".").map(s => s.trim()).filter(Boolean), idx = parts.findIndex(p => p.toLowerCase() === tok.toLowerCase());
if (idx >= 0) parts.splice(idx, 1); else parts.push(tok);
inp.value = state.q = parts.join("."); applyFilter();
}
function applyFilter() {
if (state.empty.size > 0) { FILTERED = []; SHOWN = 36; renderCards(); return; }
const groups = state.q.split(/[,，]/).map(g => g.trim().toLowerCase()).filter(Boolean);
FILTERED = ALL_DATA.filter(d => {
if (state.type.size && !state.type.has(d.type)) return false;
if (state.brand.size && !state.brand.has(d.brand)) return false;
if (state.plat.size && ![...state.plat].some(x => (d.platform || "").includes(x))) return false;
if (state.src.size && ![...state.src].some(k => Boolean(d[k]))) return false;
if (state.socket.size && (d.type !== "CPU" || ![...state.socket].some(s => (d.socket || "").toUpperCase().includes(s)))) return false;
if (state.igpu.size && (d.type !== "CPU" || !state.igpu.has((d.has_igpu || d.igpu_model) ? "YES" : "NO"))) return false;
if (state.isa.size && !state.isa.has(getIsaTag(d))) return false;
if (state.aiSource.size > 0 && ![...state.aiSource].some(src => d.ai_sources && d.ai_sources[src])) return false;
const mTokens = memTokens(d);
if (state.ram.size && ![...state.ram].some(r => mTokens.some(t => t === r || (r === "LPDDR5" && t === "LPDDR5X") || (r === "GDDR6" && t === "GDDR6X") || (r === "HBM" && t.startsWith("HBM"))))) return false;
if (groups.length) {
const blob = [d.name, d.series, d.architecture, d.isa, d.codename, d.die_layout, d.die_layout2, d.core_layout, d.socket, d.igpu_model, d.igpu_cores, d.memory_type, d.max_memory_speed, d.memory_type2, d.max_memory_speed2, d.bandwidth, fmtCapStr(d.vram), fmtCapStr(d.max_ram), d.bus_width, d.pcie, d.pcie2, d.tdp, d.max_turbo_power, d.tjmax, d.process, d.l3_cache, d.npu_ai, d.launch_date, d.platform, d.brand, ...mTokens].join(" ").replace(/[®™]/g, "").toLowerCase();
if (!groups.some(g => g.replace(/\b(\d).(\d{1,2})\b/g, "$1\0$2").split(".").map(s => s.replace(/\0/g, ".").replace(/[®™]/g, "").trim()).filter(Boolean).every(t => blob.includes(t)))) return false;
}
return true;
});
const getters = { cpu: d => numVal(d.cpu_score), gpu: d => numVal(d.gpu_score), cores: d => (d.cores || numVal(d.igpu_cores)), threads: d => d.threads || 0, boost: d => numVal(d.boost_clock || d.igpu_maxclock), l3: d => cacheMB(d.l3_cache), vram: d => (cacheMB(d.vram) || cacheMB(d.max_ram)), memspeed: d => Math.max(numVal(d.max_memory_speed), numVal(d.max_memory_speed2)), bw: d => (numVal(d.bandwidth) || estBW(d)), tdp: d => numVal(d.tdp), ai8: d => numVal(d.ai_q4_8b), ai14: d => numVal(d.ai_q4_14b), ai32: d => numVal(d.ai_q4_32b), ai70: d => numVal(d.ai_q4_70b), npu: d => numVal(d.npu_ai) };
FILTERED.sort((a, b) => state.sort === "name" ? state.dir * (a.name || "").localeCompare(b.name || "") : (state.dir === -1 ? gettersstate.sort - gettersstate.sort : gettersstate.sort - gettersstate.sort));
SHOWN = 36; renderCards();
}
// ==================== [4/8] 複合條件過濾引擎結束 ====================



// ==================== [5/8] 儀錶盤卡片渲染（SCHEMA_58 雙晶片/雙記憶體/雙PCIe與AI算力） ====================
function cardHTML(d, idx) {
const isSel = SELECTED.some(x => x.name === d.name), noSpec = !d.cores && !d.boost_clock && !d.base_clock && !d.igpu_cores && !d.igpu_maxclock, qParts = state.q.toLowerCase().split(".").map(s => s.trim());
const isOn = t => qParts.includes(String(t || "").replace(/[®™()]/g, "").trim().toLowerCase()) ? "on" : "", mkTag = (txt, cls, filterVal) => txt ? <span class="${cls} clk-tag ${isOn(filterVal || txt)}" title="${filterVal || txt}" onclick="toggleTagFilter('${String(filterVal || txt).replace(/'/g, "\\'")}')">${txt}</span> : <span class="${cls} empty-tag">-</span>;
const layoutBadge = d.core_layout ?  (${d.core_layout}) : "";
const coreStr = noSpec ? "待補全 / OEM 規格" : (d.type === "CPU" ? ${d.cores ? d.cores + "核" + layoutBadge : "-"}${d.threads ? " / " + d.threads + "線程" : ""} : ${d.igpu_cores || "-"}${d.vram ? " · " + fmtCapStr(d.vram) : ""});
const cBase = d.type === "CPU" ? d.base_clock : d.igpu_clock, cMax = d.type === "CPU" ? d.boost_clock : d.igpu_maxclock;
const clkLines = noSpec ? <div class="metric-val tnum">-</div> : (cBase && cMax ? <div class="metric-val tnum">${cBase} → ${cMax}</div> : <div class="metric-val tnum">${cMax || cBase || "-"}</div>);
const igClkStr = [d.igpu_clock, d.igpu_maxclock].filter(Boolean).join("→"), igSub = [d.igpu_cores, igClkStr].filter(Boolean).join(" · ");
const capTag = d.vram ? VRAM:${fmtCapStr(d.vram)} : (d.max_ram ? RAM:${fmtCapStr(d.max_ram)} : null);
const mem1 = [d.memory_type, d.max_memory_speed].filter(Boolean).join(" "), mem2 = [d.memory_type2, d.max_memory_speed2].filter(Boolean).join(" ");
const memStr = [capTag, [mem1, mem2].filter(Boolean).join("/"), d.bus_width].filter(Boolean).join(" ") || null;
const dieStr = [d.die_layout, d.die_layout2].filter(Boolean).join("+"), codeStr = [d.codename, dieStr].filter(Boolean).join("·") || null;
const pcieVer = [d.pcie, d.pcie2].filter(Boolean).join("/"), pcieStr = pcieVer ? ${pcieVer}${d.pcie_lanes ? " x" + d.pcie_lanes : ""} : null;
const pwrStr = d.tdp ? ${d.tdp}${d.max_turbo_power ? "/" + d.max_turbo_power : ""} : null;
const tagSlots = [d.architecture, d.npu_ai || getIsaTag(d), codeStr, d.socket || d.launch_date, pcieStr, memStr, d.bandwidth, pwrStr, d.process, d.tjmax ? TjMax:${d.tjmax} : d.launch_date];
const cN = numVal(d.cpu_score), sN = numVal(d.cpu_single_score), gN = numVal(d.gpu_score), barM = scorePct(cN), barS = Math.min(100, Math.round(sN / 4500 * 100)), barG = scorePct(gN);
const mkBar = (w, hi) => <div style="height:2.5px;background:#1e293b;border-radius:2px;margin:3px 0 4px;overflow:hidden"><div style="height:100%;width:${w}%;background:${hi ? "#F59E0B" : "#38BDF8"}"></div></div>;
const scoreCol = d.type === "CPU" ? <div style="text-align:right"><div class="metric-lbl">CPU 分數</div><div class="metric-val tnum" style="${scoreTier(cN)}">多核: ${fmtScore(d.cpu_score)}</div>${mkBar(barM, cN > 72000)}<div class="metric-val tnum" style="${sN > 3200 ? "color:#38BDF8" : "color:#CBD5E1"}">單核: ${fmtScore(d.cpu_single_score)}</div>${mkBar(barS, sN > 3800)}</div> : <div style="text-align:right"><div class="metric-lbl">GPU 分數</div><div class="metric-val tnum" style="${scoreTier(gN)}">渲染: ${fmtScore(d.gpu_score)}</div>${mkBar(barG, gN > 72000)}</div>;
const igRow = d.type === "CPU" ? <div style="grid-column:1/-1;border-top:1px solid rgba(30,41,59,.85);padding-top:6px;margin-top:2px;display:flex;justify-content:space-between;align-items:flex-start;gap:8px"><div style="min-width:0"><div style="display:flex;align-items:baseline;gap:6px"><span class="metric-lbl">內顯:</span><span class="tnum" style="font-size:12px;font-weight:600;color:#CBD5E1;word-break:break-word">${(d.has_igpu || d.igpu_model) ? (d.igpu_model || "有") : "無"}</span></div>${igSub ? ${igSub} : ""}</div><div class="tnum" style="font-size:12px;font-weight:600;white-space:nowrap;${scoreTier(gN)}">GPU: ${fmtScore(d.gpu_score)}</div></div> : "";
const aiCell = (lbl, raw, slotKey) => {
let displayVal = raw || (d.ai_sources && Object.values(d.ai_sources).find(x => x?.[slotKey])?.[slotKey]);
if (state.aiSource.size > 0 && d.ai_sources) { for (const k of state.aiSource) if (d.ai_sources[k]?.[slotKey]) { displayVal = d.ai_sources[k][slotKey]; break; } }
const s = String(displayVal || "").trim(), n = numVal(s), col = aiTier(n), numTxt = s.startsWith("(") ? (${n.toFixed(1)}) : n.toFixed(1), val = n > 0 ? <span class="tnum" style="font-size:13px;font-weight:700;color:${col}">${numTxt}</span><span style="font-size:9px;color:#64748b;margin-left:1px">t/s</span> : <span style="color:#475569">-</span>;
return <div class="ai-chip"><span class="ai-chip-name" style="color:#64748b">${lbl}</span><div class="ai-chip-val">${val}</div></div>;
};
const srcSlots = [["GitHub", "source_github", "GitHub"], ["Wikipedia", "source_wikipedia", "Wikipedia"], ["OpenBench", "source_openbenchmarking", "OpenBenchmarking"], ["Blender", "source_blender", "Blender"]].map(([lbl, key, raw]) => d[key] ? mkTag(lbl, "badge", raw) : <span class="badge empty-tag">-</span>).join("");
return <article class="hw-card ${isSel ? "selected" : ""}"><div><div class="card-top"><div style="flex:1;min-width:0;overflow:hidden"><div class="badges badge-row-4"><span class="badge clk-tag ${isOn(d.type)}" onclick="toggleTagFilter('${d.type}')">${d.type || "-"}</span><span class="badge clk-tag ${isOn(d.brand)}" style="${brandStyle(d.brand)}" onclick="toggleTagFilter('${d.brand}')">${d.brand || "-"}</span>${mkTag(d.series, "badge")}${mkTag(d.platform, "badge")}</div><div class="badges badge-row-4" style="margin-top:4px">${srcSlots}</div><h3 class="hw-title">${d.name}</h3></div><button class="cmp-btn ${isSel ? "active" : ""}" onclick="toggleCmp(${idx})">${isSel ? "✓ 已選" : "+ 對比"}</button></div><div class="metrics-box"><div><div class="metric-lbl">${d.type === "CPU" ? "核心數與時脈" : "繪圖核心與時脈"}</div><div class="metric-val tnum">${coreStr}</div>${clkLines}</div><div><div class="metric-lbl">快取層級</div><div class="metric-val tnum cache-row"><span class="cache-k">L1</span><span>${d.l1_cache || "-"}</span></div><div class="metric-val tnum cache-row"><span class="cache-k">L2</span><span>${d.l2_cache || "-"}</span></div><div class="metric-val tnum cache-row"><span class="cache-k">L3</span><span>${d.l3_cache || "-"}</span></div></div>${scoreCol}${igRow}</div><div class="meta-tags">${tagSlots.map(t => mkTag(t, "meta-tag")).join("")}</div></div><div class="ai-strip">${aiCell("Q3.5 9B", d.ai_q4_8b, "ai_q4_8b")}${aiCell("Q4 35BA3B", d.ai_q4_70b, "ai_q4_70b")}${aiCell("G 26B A4B", d.ai_q4_32b, "ai_q4_32b")}${aiCell("G 31B", d.ai_q4_14b, "ai_q4_14b")}</div></article>;
}
function renderCards() {
const slice = FILTERED.slice(0, SHOWN);
document.getElementById("cardsGrid").innerHTML = slice.map((d, i) => cardHTML(d, i)).join("");
const mb = document.getElementById("moreBtn"); if (mb) mb.style.display = SHOWN < FILTERED.length ? "inline-block" : "none";
document.getElementById("statusPill").textContent = 顯示 ${slice.length} / ${FILTERED.length} 筆 (總庫 ${ALL_DATA.length});
}
// ==================== [5/8] 儀錶盤卡片渲染結束 ====================



// ==================== [6/8] 比較艙 SCHEMA_58 獨立原子引擎與即時拖曳移動縮放 ====================
let CMP_OPEN = true, CMP_DIFF = false, CMP_CAT = "all", cmpDial = null;
const cmpScFmt = v => { const n = numVal(v); return n > 0 ? <span class="tnum" style="${scoreTier(n)}">${fmtScore(v)}</span> : <span style="color:#475569">-</span>; };
const cmpAiFmt = v => { const s = String(v || "").trim(), n = numVal(s); if (n <= 0) return <span style="color:#475569">-</span>; const numTxt = s.startsWith("(") ? (${n.toFixed(1)}) : n.toFixed(1), warn = s.includes("需分載") ? <span style="font-size:10px;color:#FB7185;margin-left:3px">需分載RAM</span> : ""; return <span class="tnum" style="font-weight:700;color:${aiTier(n)}">${numTxt}</span><span style="font-size:10px;color:#64748b;margin-left:2px">t/s</span>${warn}; };
const CMP_GROUPS = {
score: [
["OpenBench 多核 / 單核", d => ${cmpScFmt(d.cpu_score)} / ${cmpScFmt(d.cpu_single_score)}, d => numVal(d.cpu_score), 1, "sc"],
["Blender 渲染", d => cmpScFmt(d.gpu_score), d => numVal(d.gpu_score), 1, "sc"],
["NPU / Tensor AI 算力", d => d.npu_ai || "-", d => numVal(d.npu_ai), 1, true],
["Q3.5 9B", d => cmpAiFmt(d.ai_q4_8b), d => numVal(d.ai_q4_8b), 1, true],
["Q4 35BA3B", d => cmpAiFmt(d.ai_q4_70b), d => numVal(d.ai_q4_70b), 1, true],
["G 26B A4B", d => cmpAiFmt(d.ai_q4_32b), d => numVal(d.ai_q4_32b), 1, true],
["G 31B", d => cmpAiFmt(d.ai_q4_14b), d => numVal(d.ai_q4_14b), 1, true]
],
arch: [
["類型 / 平台 / 發布", d => ${d.type} · ${d.platform || "-"} · ${d.launch_date || "-"}],
["微架構 / 指令集", d => ${d.architecture || "-"} / ${d.isa || "-"}],
["研發代號 / 晶片拓撲", d => ${d.codename || "-"} · ${[d.die_layout, d.die_layout2].filter(Boolean).join(" + ") || "-"}],
["CPU 核心 / 異構 / 線程", d => d.type === "CPU" ? ${d.cores || "-"}${d.core_layout ? " (" + d.core_layout + ")" : ""} / ${d.threads || "-"} : "-", d => d.cores || 0, 1],
["CPU 加速 / 基礎時脈", d => d.type === "CPU" ? ${d.boost_clock || "-"} / ${d.base_clock || "-"} : "-", d => numVal(d.boost_clock), 1],
["L1 / L2 / L3 快取", d => ${d.l1_cache || "-"} / ${d.l2_cache || "-"} / ${d.l3_cache || "-"}, d => cacheMB(d.l3_cache), 1]
],
mem: [
["插槽 / PCIe / 通道", d => ${d.socket || "-"} / ${[d.pcie, d.pcie2].filter(Boolean).join(" · ") || "-"} (${d.pcie_lanes ? d.pcie_lanes + "L" : "-"})],
["最大支援 RAM / 通道", d => ${fmtCapStr(d.max_ram) || "-"} (${d.memory_channels ? d.memory_channels + "ch" : "-"}), d => cacheMB(d.max_ram), 1],
["GPU 顯存容量 (VRAM)", d => fmtCapStr(d.vram) || "-", d => cacheMB(d.vram), 1],
["主記憶體 / 速率", d => ${d.memory_type || "-"} / ${d.max_memory_speed || "-"}, d => numVal(d.max_memory_speed), 1],
["次記憶體 / 速率", d => d.memory_type2 ? ${d.memory_type2} / ${d.max_memory_speed2 || "-"} : "-"],
["匯流排位寬 / 頻寬", d => ${d.bus_width || "-"} / ${d.bandwidth || "-"}, d => numVal(d.bandwidth), 1, true]
],
power: [
["基礎 TDP / 最高睿頻功耗", d => ${d.tdp || "-"} / ${d.max_turbo_power || "-"}, d => numVal(d.tdp), -1],
["製程 / TjMax / 不鎖頻", d => ${d.process || "-"} / ${d.tjmax || "-"} / ${d.unlocked || "-"}],
["內顯型號", d => d.type === "CPU" ? ((d.has_igpu || d.igpu_model) ? (d.igpu_model || "有") : "無") : "獨立顯示卡"],
["繪圖核心數 (iGPU/GPU)", d => d.igpu_cores || "-", d => numVal(d.igpu_cores), 1],
["繪圖基礎 / 加速時脈", d => (d.igpu_clock || d.igpu_maxclock) ? ${d.igpu_clock || "-"} / ${d.igpu_maxclock || "-"} : "-", d => numVal(d.igpu_maxclock || d.igpu_clock), 1]
]
};
CMP_GROUPS.all = [...CMP_GROUPS.score, ...CMP_GROUPS.arch, ...CMP_GROUPS.mem, ...CMP_GROUPS.power];
function toggleCmp(idx) {
const item = FILTERED[idx]; if (!item) return;
const pos = SELECTED.findIndex(x => x.name === item.name);
if (pos >= 0) SELECTED.splice(pos, 1); else if (SELECTED.length < 4) { SELECTED.push(item); CMP_OPEN = true; }
renderCards(); renderCompare();
}
function bindDockMoveResize(dock) {
const hdr = dock.querySelector(".dock-header"), minW = Math.min(window.innerWidth - 16, 340), maxW = window.innerWidth - 16, minH = 260, maxH = window.innerHeight - 16;
const startDrag = (e, mode, dir = "") => {
if (mode === "move" && e.target.closest("button")) return;
e.preventDefault(); const r = dock.getBoundingClientRect(), ox = e.clientX - r.left, oy = e.clientY - r.top;
const onMove = ev => { dock.style.setProperty("--dock-r", "auto"); if (mode === "move") { dock.style.setProperty("--dock-l", ${Math.min(window.innerWidth - r.width - 8, Math.max(8, ev.clientX - ox))}px); dock.style.setProperty("--dock-t", ${Math.min(window.innerHeight - 60, Math.max(8, ev.clientY - oy))}px); } if (dir === "l") { const nl = Math.min(r.right - minW, Math.max(8, ev.clientX)); dock.style.setProperty("--dock-l", ${nl}px); dock.style.setProperty("--dock-w", ${Math.min(maxW, r.right - nl)}px); } if (dir === "r") { dock.style.setProperty("--dock-l", ${r.left}px); dock.style.setProperty("--dock-w", ${Math.min(window.innerWidth - r.left - 8, Math.max(minW, ev.clientX - r.left))}px); } if (dir === "t") { const nt = Math.min(r.bottom - minH, Math.max(8, ev.clientY)); dock.style.setProperty("--dock-t", ${nt}px); dock.style.setProperty("--dock-h", ${Math.min(maxH, r.bottom - nt)}px); } if (dir === "b") { dock.style.setProperty("--dock-t", ${r.top}px); dock.style.setProperty("--dock-h", ${Math.min(window.innerHeight - r.top - 8, Math.max(minH, ev.clientY - r.top))}px); } };
const onUp = () => { window.removeEventListener("pointermove", onMove); window.removeEventListener("pointerup", onUp); };
window.addEventListener("pointermove", onMove); window.addEventListener("pointerup", onUp);
};
if (hdr) hdr.onpointerdown = e => startDrag(e, "move"); dock.querySelectorAll(".rz").forEach(el => el.onpointerdown = e => startDrag(e, "rz", el.dataset.dir));
}
// ==================== [6/8] 比較艙引擎結束 ====================



// ==================== [7/8] 右側收合比較艙渲染與排序/清除按鈕綁定 ====================
function renderCompare() {
const dock = document.getElementById("compareDock"); if (!dock) return;
if (!SELECTED.length) { dock.style.display = "none"; return; }
dock.style.display = "flex"; dock.className = CMP_OPEN ? "expanded" : "mini";
if (!CMP_OPEN) {
dock.innerHTML = <div style="display:flex;align-items:center;gap:8px"><button class="cmp-btn active" onclick="CMP_OPEN=true;renderCompare()">◀ 展開對比 (${SELECTED.length}/4)</button><button class="cmp-btn" onclick="SELECTED=[];renderCards();renderCompare()">清空</button></div>;
return;
}
const rows = (CMP_GROUPS[CMP_CAT] || CMP_GROUPS.all).filter(r => !CMP_DIFF || SELECTED.length < 2 || new Set(SELECTED.map(s => r1)).size > 1);
const body = rows.map(([k, fn, numFn, dir, bar]) => {
const vals = numFn ? SELECTED.map(numFn) : [], best = numFn && SELECTED.length > 1 ? (dir === -1 ? Math.min(...vals.filter(v => v > 0)) : Math.max(...vals)) : 0, maxV = bar ? Math.max(...vals, 1) : 1;
return <tr><td>${k}</td>${SELECTED.map((s, idx) => { const txt = fn(s), v = numFn ? vals[idx] : 0, win = best > 0 && v === best, pct = bar === "sc" ? scorePct(v) : Math.round(v / maxV * 100), bCol = bar === "sc" && v > 72000 ? "background:#F59E0B" : ""; return <td class="${win ? "win-val" : ""}">txt{bar && v > 0 ? <div class="prog-bg"><div class="prog-fill" style="width:${pct}%;${bCol}"></div></div> : ""}; }).join("")}</tr>;
}).join("");
const thCols = SELECTED.map((s, i) => <th><div style="display:flex;align-items:flex-start;justify-content:space-between;gap:4px"><span>${s.name.replace(/\s+with\s+.*$/i, "")}</span><button type="button" class="th-del" onclick="SELECTED.splice(${i},1);renderCards();renderCompare()">✕</button></div></th>).join("");
dock.innerHTML = <div class="rz l" data-dir="l"></div><div class="rz r" data-dir="r"></div><div class="rz t" data-dir="t"></div><div class="rz b" data-dir="b"></div><div class="dock-header" title="按住即時拖曳移動視窗"><span style="font-size:.75rem;color:#94a3b8;font-weight:700">☰ 已選 ${SELECTED.length}/4 項對比</span><div style="display:flex;gap:5px;align-items:center"><button class="cmp-btn ${CMP_DIFF ? "active" : ""}" onclick="CMP_DIFF=!CMP_DIFF;renderCompare()">只看差異</button><button class="cmp-btn" onclick="SELECTED=[];renderCards();renderCompare()">清空</button><button class="th-del" style="padding:3px 7px;font-size:.75rem" title="收起為右側浮動條" onclick="CMP_OPEN=false;renderCompare()">✕</button></div></div><div class="dial-group" style="margin-top:6px"><span class="dial-label">維度</span><div class="dial-wheel" id="cmpTabDial"></div></div><div class="cmp-scroll"><table id="cmpTable"><thead><tr><th>項目</th>${thCols}</tr></thead><tbody>${body || 所有項目規格完全相同}</tbody></table></div>;
const tabs = [{ val: "all", label: "全部規格" }, { val: "score", label: "核心跑分" }, { val: "arch", label: "運算架構" }, { val: "mem", label: "記憶體介面" }, { val: "power", label: "功耗與繪圖" }];
cmpDial = new DialWheel(document.getElementById("cmpTabDial"), tabs, { idx: Math.max(0, tabs.findIndex(t => t.val === CMP_CAT)), onChange: it => { CMP_CAT = it.val; renderCompare(); } });
bindDockMoveResize(dock);
}
function syncSortBubble(isReset) {
const b = document.getElementById("sortDirBtn"); if (!b) return;
b.textContent = isReset ? "已重置 ↑" : (state.dir === 1 ? "升序 ↑" : "降序 ↓"); b.classList.toggle("reset-state", !!isReset);
}
function resetAllFilters() {
const inp = document.getElementById("searchInput"); if (inp) inp.value = "";
state.q = ""; [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource, state.empty].forEach(s => s.clear());
filterDials.forEach(d => { d.idx = 0; d.setEmpty(false); d.render(); }); applyFilter();
}
syncSortBubble(false);
if (document.getElementById("sortDirBtn")) document.getElementById("sortDirBtn").onclick = () => {
if (state.sort === "name" && state.dir === 1) { state.dir = -1; syncSortBubble(false); } else if (state.dir === -1) { state.dir = 1; syncSortBubble(false); } else { state.sort = "name"; state.dir = 1; sortDial.idx = 0; sortDial.render(); syncSortBubble(true); }
applyFilter();
};
// ==================== [7/8] 比較艙渲染與排序按鈕綁定結束 ====================



// ==================== [8/8] 搜尋框清除按鈕、無限滾動與雙模式資料載入 ====================
const searchEl = document.getElementById("searchInput");
if (searchEl) {
const clrBtn = document.createElement("button"); clrBtn.type = "button"; clrBtn.id = "clearFilterBtn"; clrBtn.className = "cmp-btn";
clrBtn.style.cssText = "display:none;white-space:nowrap;border-color:rgba(244,63,94,.45);background:rgba(244,63,94,.14);color:#FDA4AF;padding:6px 10px;border-radius:10px;font-weight:600";
clrBtn.onclick = resetAllFilters; searchEl.insertAdjacentElement("afterend", clrBtn);
const origApply = applyFilter;
applyFilter = () => { origApply(); const cnt = (state.q.trim() ? state.q.split(/[.,，]/).filter(Boolean).length : 0) + [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource, state.empty].reduce((a, s) => a + s.size, 0); clrBtn.style.display = cnt > 0 ? "inline-flex" : "none"; clrBtn.textContent = window.innerWidth <= 768 ? "✕" : ✕ 清除篩選 (${cnt}); };
searchEl.oninput = e => { state.q = e.target.value; applyFilter(); };
}
const moreEl = document.getElementById("moreBtn");
if (moreEl) { moreEl.onclick = () => { SHOWN += 36; renderCards(); }; new IntersectionObserver(e => { if (e[0].isIntersecting && SHOWN < FILTERED.length) { SHOWN += 36; renderCards(); } }, { rootMargin: "300px" }).observe(moreEl); }
function bootData(data) { ALL_DATA = data; applyFilter(); }
function bootFail(err) { const p = document.getElementById("statusPill"); if (p) p.textContent = "資料載入失敗: " + err.message; }
if (location.protocol === "file:") {
const s = document.createElement("script");
s.src = "data.js?t=" + Date.now();
s.onload = () => { if (window.SILICONBENCH_DATA) bootData(window.SILICONBENCH_DATA); else bootFail(new Error("data.js 未定義資料")); };
s.onerror = () => bootFail(new Error("找不到 data.js（請先執行 python run_all.py 產生資料檔）"));
document.head.appendChild(s);
} else {
fetch("data.json?t=" + Date.now()).then(r => r.json()).then(bootData).catch(bootFail);
}
// ==================== [8/8] 全部初始化結束 ====================