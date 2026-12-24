// ==================== [1A/8] 全域狀態、工具函數與卡片/中欄三區塊樣式 ====================
let ALL_DATA = [], FILTERED = [], SHOWN = 36, SELECTED = [], ACTIVE_DIAL = null, SCORE_SCALE = { cpuMultiMax: 7058, cpuSingleMax: 4500, gpuMax: 21000 };
const state = { q: "", chips: [], sort: "cpu", dir: -1, type: new Set(), brand: new Set(), plat: new Set(), src: new Set(), ram: new Set(), socket: new Set(), igpu: new Set(), isa: new Set(), aiSource: new Set(), empty: new Set(), cascade: true };
const fmtScore = v => { if (!v) return "-"; const s = String(v).trim(), n = Number(s.replace(/[()\[\]]/g, "")); if (!(n > 0)) return "-"; const num = n.toLocaleString(); return s.startsWith("(") ? `(${num})` : (s.startsWith("[") ? `[${num}]` : num); };
const numVal = s => { const m = String(s || "").match(/\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : 0; };
const cacheMB = s => { const v = numVal(s); return /kb/i.test(s || "") ? v / 1024 : (/tb/i.test(s || "") ? v * 1048576 : (/gb/i.test(s || "") ? v * 1024 : v)); };
const fmtCapStr = v => { if (!v) return null; const s = String(v).trim(); return /[a-z]/i.test(s) ? s : (Number(s) >= 1024 ? `${(Number(s) / 1024).toFixed(1).replace(/\.0$/, "")}TB` : `${s}GB`); };
const estBW = d => { const t = numVal(d.ai_q4_8b); return t > 0 ? t * 5.5 / (d.type === "GPU" ? 0.8 : 0.65) : 0; };
const brandStyle = b => ({ AMD: "background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.4);color:#F87171", NVIDIA: "background:rgba(34,197,94,.15);border:1px solid rgba(34,197,94,.4);color:#4ADE80", Intel: "background:rgba(59,130,246,.15);border:1px solid rgba(59,130,246,.4);color:#60A5FA", Apple: "background:rgba(226,232,240,.15);border:1px solid rgba(226,232,240,.4);color:#F1F5F9" }[b] || "background:rgba(148,163,184,.15);border:1px solid rgba(148,163,184,.35);color:#CBD5E1");
const updateScoreScale = list => {
  const cpus = list.map(d => numVal(d.cpu_score)).filter(v => v > 0);
  const singles = list.map(d => numVal(d.cpu_single_score)).filter(v => v > 0);
  const gpus = list.map(d => numVal(d.gpu_score)).filter(v => v > 0);
  if (cpus.length) SCORE_SCALE.cpuMultiMax = Math.max(...cpus);
  if (singles.length) SCORE_SCALE.cpuSingleMax = Math.max(...singles);
  if (gpus.length) SCORE_SCALE.gpuMax = Math.max(...gpus);
};
const scorePct = (n, kind = "cpu") => {
  const maxVal = kind === "gpu" ? SCORE_SCALE.gpuMax : (kind === "single" ? SCORE_SCALE.cpuSingleMax : SCORE_SCALE.cpuMultiMax);
  return n <= 0 || maxVal <= 0 ? 0 : Math.min(100, Math.round(n / maxVal * 100));
};
const scoreTier = (n, kind = "cpu") => {
  const pct = scorePct(n, kind);
  if (n <= 0) return "color:#475569";
  // 漸變色彩：紅(0%) → 橙(25%) → 紫(50%) → 藍(75%) → 綠(100%)
  const hue = pct * 1.2; // 0-120 (紅到綠)
  const sat = 85 + pct * 0.1; // 85-95%
  const light = 55 + pct * 0.1; // 55-65%
  return `color:hsl(${hue},${sat}%,${light}%);text-shadow:0 0 ${pct > 75 ? 12 : 8}px hsla(${hue},${sat}%,${light}%,.4)`;
};
const aiTier = n => n <= 0 ? "#475569" : (n > 60 ? "#34D399" : (n >= 10 ? "#60A5FA" : "#FB7185"));
const SB_CSS_A = [
  ".tnum{font-variant-numeric:tabular-nums}.clk-tag{cursor:pointer;transition:.15s}.clk-tag:hover{border-color:#38BDF8!important;color:#38BDF8!important}.clk-tag.on{border-color:#3B82F6!important;background:rgba(59,130,246,.22)!important;color:#93C5FD!important}",
  ".card-top{display:flex!important;align-items:flex-start!important;gap:6px!important;width:100%!important;overflow:hidden}.cmp-btn{flex:0 0 auto!important;white-space:nowrap!important}",
  ".badge-row-4{display:grid!important;grid-template-columns:minmax(0,.62fr) minmax(0,.78fr) minmax(0,1.25fr) minmax(0,1.35fr)!important;gap:4px!important;width:100%}",
  ".meta-tags{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:4px!important;width:100%}.badge-row-4 .badge,.meta-tags .meta-tag{display:block!important;width:100%!important;text-align:center!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;padding:3px 2px!important;font-size:clamp(9px,2.1vw,10.5px)!important;box-sizing:border-box!important}.empty-tag{opacity:.3;cursor:default}",
  ".ai-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));width:100%;overflow:hidden}.ai-chip{min-width:0;overflow:hidden;padding:6px 2px!important;text-align:center}.ai-chip-name{display:block;font-size:clamp(9px,2.4vw,11px)!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ai-chip+.ai-chip{border-left:1px solid #1e293b}",
  ".metrics-box{display:grid!important;grid-template-columns:minmax(0,1.42fr) minmax(0,.90fr) minmax(0,.98fr)!important;gap:6px!important;align-items:start!important}.metrics-box .metric-lbl{white-space:nowrap!important;font-size:clamp(10px,.85vw,11px)!important}.metrics-box .metric-val,.metrics-box .metric-val>div,.metrics-box .ig-line{white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;font-size:clamp(11px,.92vw,12.5px)!important;line-height:1.45!important;padding-left:0!important;margin-left:0!important}.spec-k{color:#64748b;margin-right:3px;font-size:11px}.cache-col{padding-left:10px;min-width:0}.cache-row{display:flex;justify-content:flex-start;align-items:center;gap:6px;white-space:nowrap}.cache-k{color:#64748b;width:20px;flex-shrink:0}.score-col{min-width:0;width:100%}.score-line{display:flex!important;justify-content:space-between!important;align-items:baseline!important;gap:4px!important;width:100%}",
  ".ig-box{grid-column:1/-1;border-top:1px solid rgba(30,41,59,.85);padding-top:6px;margin-top:2px;display:grid;grid-template-columns:minmax(0,2.32fr) minmax(0,.98fr);gap:6px;align-items:start}.ig-left{display:flex;flex-direction:column;min-width:0}.ig-head{display:flex;align-items:flex-start;gap:6px;min-width:0}.ig-head>.metric-lbl{flex:0 0 auto;line-height:1.45}.ig-col{display:flex;flex-direction:column;align-items:flex-start;min-width:0;flex:1 1 auto}.ig-col>*{display:block;width:100%;text-align:left;padding:0!important;margin:0!important}"
];
document.head.insertAdjacentHTML("beforeend", `<style>${SB_CSS_A.join("")}</style>`);
// ==================== [1A/8] 全域狀態與卡片樣式結束 ====================



// ==================== [1B/8] 滾輪、搜尋泡泡、連動按鈕與手機工具列初始化 ====================
const SB_CSS_B = [
  ".dial-wheel{position:relative;overflow:hidden;touch-action:pan-y;user-select:none;-webkit-user-select:none;cursor:grab;min-height:28px;height:28px;flex:1 1 auto;min-width:0;display:flex;align-items:center;justify-content:center;mask-image:linear-gradient(90deg,transparent 0%,#000 18%,#000 82%,transparent 100%);-webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 18%,#000 82%,transparent 100%)}.dial-center-frame{position:absolute;top:2px;bottom:2px;width:78%;min-width:44px;border:1px solid #3B82F6;background:rgba(59,130,246,.14);border-radius:7px;pointer-events:none}.dial-track{position:relative;width:100%;height:100%;display:flex;align-items:center;justify-content:center}.dial-item{position:absolute;white-space:nowrap;font-size:.74rem;font-weight:600;display:inline-flex;align-items:center;gap:4px;will-change:transform,opacity;padding:4px 6px;cursor:pointer}",
  ".sb-top-row{display:flex!important;flex-wrap:nowrap!important;align-items:stretch!important;gap:6px!important;width:100%;max-width:100%;box-sizing:border-box}.sb-search-wrap{position:relative;flex:1 1 auto!important;min-width:0!important;display:flex;flex-wrap:wrap;align-items:center;align-content:flex-start;gap:4px;background:rgba(15,23,42,.85);border:1px solid rgba(51,65,85,.9);border-radius:10px;padding:4px 8px;min-height:36px;max-height:92px;overflow-y:auto;-webkit-overflow-scrolling:touch;box-sizing:border-box}.sb-search-wrap:focus-within{border-color:#3B82F6}.sb-search-wrap #searchInput{flex:1 1 90px!important;width:auto!important;min-width:70px!important;height:24px!important;border:none!important;background:transparent!important;padding:1px 2px!important;outline:none!important;box-shadow:none!important}.q-chip{display:inline-flex;align-items:center;gap:4px;height:24px;padding:0 7px;border-radius:999px;font-size:.74rem;font-weight:600;background:rgba(59,130,246,.2);border:1px solid rgba(59,130,246,.5);color:#93C5FD;white-space:nowrap;box-sizing:border-box}.q-chip button{border:none;background:none;color:#93C5FD;cursor:pointer;padding:0 1px;font-size:.78rem;line-height:1}.q-chip button:hover{color:#FFF}",
  ".sb-top-row .dial-group{flex:0 0 118px!important;width:118px!important;min-width:0!important;max-width:118px!important;padding:3px 6px!important;gap:3px!important;display:flex!important;align-items:center!important}.sb-top-row .dial-group .dial-center-frame{min-width:0!important;width:94%!important}.sb-top-row #sortDirBtn,#mobileFilterToggle,#clearFilterBtn,#cascadeToggleBtn{flex:0 0 auto!important;white-space:nowrap!important;display:inline-flex;align-items:center;justify-content:center;border-radius:10px;font-size:.74rem;font-weight:600;padding:4px 9px;cursor:pointer;transition:.15s}#cascadeToggleBtn{background:rgba(30,41,59,.85);border:1px solid rgba(148,163,184,.3);color:#94A3B8}#cascadeToggleBtn.active{background:rgba(59,130,246,.22);border-color:#3B82F6;color:#93C5FD;box-shadow:0 0 10px rgba(59,130,246,.2)}.pop-chip.disabled-opt{opacity:.26!important;pointer-events:none!important;filter:grayscale(1)}#mobileFilterToggle{display:none}",
  "#compareDock{overscroll-behavior:contain;box-sizing:border-box}#compareDock .cmp-scroll{flex:1 1 auto;min-height:0;overflow:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;touch-action:pan-x pan-y;margin-top:6px}#compareDock #cmpTable{width:100%;border-collapse:separate;border-spacing:0}#compareDock #cmpTable th:first-child,#compareDock #cmpTable td:first-child{position:sticky;left:0;z-index:2;background:#0f172a;box-shadow:2px 0 6px rgba(2,6,23,.45)}#compareDock #cmpTable thead th{position:sticky;top:0;z-index:3;background:#0f172a}#compareDock #cmpTable thead th:first-child{z-index:4}",
  "@media(min-width:769px){.sb-drawer-grid{display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr))!important;gap:6px!important;align-items:stretch!important}.sb-drawer-grid .dial-group{display:flex!important;align-items:center!important;gap:4px!important;padding:4px 8px!important;height:38px!important;box-sizing:border-box!important;overflow:hidden!important}.sb-drawer-grid .dial-label,.sb-drawer-grid .dial-group>span:first-child{width:auto!important;min-width:42px!important;flex:0 0 auto!important;text-align:left!important;white-space:nowrap!important}}",
  "@media(max-width:768px){html,body{max-width:100vw;overflow-x:hidden}.sb-sticky-bar{position:sticky;top:0;z-index:40;width:100%;max-width:100%;box-sizing:border-box;transition:transform .25s ease;backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}.toolbar-hidden{transform:translateY(-105%)}.sb-top-row{flex-wrap:wrap!important}.sb-search-wrap{flex:1 1 100%!important;width:100%!important;max-height:92px!important}.sb-search-wrap #searchInput{font-size:16px!important}.sb-top-row .dial-group{flex:1 1 88px!important;width:auto!important;min-width:76px!important;max-width:none!important;min-height:32px!important;padding:2px 4px!important}.sb-top-row .dial-wheel{mask-image:none!important;-webkit-mask-image:none!important}.sb-top-row .dial-label,.sb-top-row .dial-group>span:first-child{display:none!important}.sb-top-row #sortDirBtn,.sb-top-row #clearFilterBtn,.sb-top-row #cascadeToggleBtn{min-height:32px!important;padding:4px 8px!important;font-size:.74rem!important}#mobileFilterToggle{display:inline-flex!important;align-items:center;gap:3px;min-height:32px!important;padding:4px 9px;border-radius:10px;font-size:.74rem;font-weight:600;background:rgba(30,41,59,.9);border:1px solid rgba(148,163,184,.3);color:#E2E8F0}#mobileFilterToggle.has-active{border-color:#3B82F6;background:rgba(59,130,246,.22);color:#93C5FD}.sb-drawer-closed{display:none!important}.sb-drawer-open{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:6px!important;padding-top:6px;width:100%!important;max-width:100%!important;box-sizing:border-box!important}.sb-drawer-open .dial-group{flex-direction:column!important;align-items:center!important;justify-content:center!important;min-height:54px!important;padding:5px 4px!important;gap:2px!important;min-width:0!important;max-width:100%!important;overflow:hidden!important;box-sizing:border-box!important}.sb-drawer-open .dial-wheel{width:100%!important;height:28px!important;min-height:28px!important;flex:none!important}.sb-drawer-open .dial-center-frame{width:88%!important}.sb-drawer-open .dial-label,.sb-drawer-open .dial-group>span:first-child{font-size:.68rem!important;line-height:1.1!important;margin:0!important;text-align:center!important}#compareDock.expanded{left:6px!important;right:6px!important;top:auto!important;bottom:max(6px,env(safe-area-inset-bottom))!important;width:calc(100vw - 12px)!important;max-width:calc(100vw - 12px)!important;height:min(76dvh,560px)!important;max-height:82dvh!important;padding:10px!important;border-radius:14px!important}#compareDock.mini{left:auto!important;right:10px!important;top:auto!important;bottom:max(12px,env(safe-area-inset-bottom))!important;width:auto!important;height:auto!important}#compareDock .rz{display:none!important}#compareDock .dock-header{cursor:default!important;padding:2px 0 4px!important}#compareDock .dock-header button,#compareDock .th-del{min-height:30px;padding:4px 9px!important}#compareDock .dial-center-frame{width:118px!important;max-width:44%!important}#compareDock #cmpTable th:first-child,#compareDock #cmpTable td:first-child{min-width:96px;max-width:108px;font-size:.72rem}#compareDock #cmpTable th:not(:first-child),#compareDock #cmpTable td:not(:first-child){min-width:138px;font-size:.75rem}}"
];
document.head.insertAdjacentHTML("beforeend", `<style>${SB_CSS_B.join("")}</style>`);

// ==================== [1C/8] 卡片縮字、狀態膠囊靠右與內顯完整顯示樣式 ====================
const SB_CSS_C = [
  ".hw-card .badge{font-size:.58rem!important;padding:2px 4px!important}.hw-card .hw-title{font-size:.82rem!important}.hw-card .metric-lbl{font-size:.58rem!important}.hw-card .metric-val{font-size:.7rem!important}.hw-card .meta-tag{font-size:.6rem!important}.hw-card .ai-chip-name{font-size:.54rem!important}.hw-card .ai-chip .tnum{font-size:11px!important}.hw-card .cmp-btn{font-size:.62rem!important;padding:3px 6px!important}",
  ".topbar{flex-wrap:nowrap!important;gap:8px!important}.logo{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:1rem!important}.status-pill{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:62%;font-size:.68rem!important;padding:4px 10px;flex:0 1 auto;margin-left:auto}",
  ".ig-col .metric-val{white-space:normal!important;overflow:visible!important;text-overflow:clip!important;word-break:break-word}"
];
document.head.insertAdjacentHTML("beforeend", `<style>${SB_CSS_C.join("")}</style>`);
// ==================== [1C/8] 卡片縮字樣式結束 ====================
window.addEventListener("DOMContentLoaded", () => {
  document.title = document.title.replace(/35/g, "58");
  document.querySelectorAll(".pro-badge, .badge, span").forEach(el => { if (el.textContent.trim() === "PRO 35") el.textContent = "PRO 58"; });
  const inp = document.getElementById("searchInput"), drawer = document.getElementById("typeDial")?.closest(".dial-group")?.parentElement;
  const bar = inp?.closest("header,.top-toolbar,.controls-wrap") || drawer?.parentElement, topRow = inp?.parentElement;
  if (!inp || !drawer || !bar || !topRow) return;
  bar.classList.add("sb-sticky-bar"); topRow.classList.add("sb-top-row"); drawer.classList.add("sb-drawer-grid", "sb-drawer-closed");
  const wrap = document.createElement("div"); wrap.className = "sb-search-wrap"; wrap.onclick = e => { if (e.target === wrap) inp.focus(); };
  inp.parentNode.insertBefore(wrap, inp); wrap.appendChild(inp);
  const cascBtn = document.createElement("button"); cascBtn.type = "button"; cascBtn.id = "cascadeToggleBtn"; cascBtn.className = "active";
  cascBtn.innerHTML = "🔗 連動"; cascBtn.title = "開啟時自動隱藏與目前條件衝突的選項；關閉則顯示全部選項";
  cascBtn.onclick = () => { state.cascade = !state.cascade; cascBtn.classList.toggle("active", state.cascade); cascBtn.innerHTML = state.cascade ? "🔗 連動" : "⛓ 獨立"; applyFilter(); };
  topRow.appendChild(cascBtn);
  const sortGrp = document.getElementById("sortDial")?.closest(".dial-group"), sortBtn = document.getElementById("sortDirBtn");
  if (sortGrp && sortGrp.parentElement !== topRow) topRow.appendChild(sortGrp);
  if (sortBtn && sortBtn.parentElement !== topRow) topRow.appendChild(sortBtn);
  const btn = document.createElement("button"); btn.type = "button"; btn.id = "mobileFilterToggle"; btn.innerHTML = "⚙ 篩選";
  btn.onclick = () => { const closed = drawer.classList.toggle("sb-drawer-closed"); drawer.classList.toggle("sb-drawer-open", !closed); btn.innerHTML = closed ? (btn.dataset.badge || "⚙ 篩選") : "▲ 收起"; filterDials.forEach(d => d.render()); };
  topRow.appendChild(btn);
  let lastY = window.scrollY;
window.addEventListener("scroll", () => { if (window.innerWidth <= 768) { const y = window.scrollY; if (y > 80 && y > lastY + 12 && drawer.classList.contains("sb-drawer-closed")) bar.classList.add("toolbar-hidden"); else if (y < lastY - 8 || y <= 30) bar.classList.remove("toolbar-hidden"); lastY = y; } }, { passive: true });
});
// ==================== [1B/8] 滾輪、搜尋泡泡、連動按鈕與手機工具列初始化結束 ====================

// ==================== [2/8] 1:1 跟手連續滑動與動態連動過濾滾輪引擎 ====================
class DialWheel {
  constructor(el, items, opts = {}) {
    if (!el) return;
    this.el = el; this.items = items; this.multi = !!opts.multi; this.selected = opts.selected || new Set(); this.userEmpty = false;
    this.idx = opts.idx || 0; this.onChange = opts.onChange || (() => {}); this.pos = this.idx; this.dragging = false; this.moved = false; this.raf = null;
    this.validVals = null; this.compactStep = !!opts.compactStep;
    const lbl = this.el.closest(".dial-group")?.querySelector(".dial-label, label, span");
    if (lbl) { this.lblEl = lbl; this.baseTitle = lbl.textContent.replace(/\s*\d+$/, "").trim(); }
    this.bind(); this.render();
    window.addEventListener("resize", () => this.renderFrames());
  }
  getActiveItems() {
    if (!this.multi || !state.cascade || !this.validVals) return this.items;
    const sub = this.items.filter(it => it.val === "ALL" || this.validVals.has(it.val) || this.selected.has(it.val));
    return sub.length > 1 ? sub : this.items;
  }
  setEmpty(flag) { this.userEmpty = flag; if (this.el?.id) flag ? state.empty.add(this.el.id) : state.empty.delete(this.el.id); }
  getStep() { const w = this.el?.clientWidth || 100; return this.compactStep ? Math.min(92, Math.max(66, Math.round(w * 0.34))) : Math.max(52, Math.round(w * 0.54)); }
  isAllSelected() { const list = this.getActiveItems(); return this.multi && !this.userEmpty && (this.selected.size === 0 || this.selected.size >= list.length - 1); }
  commitIndex(targetIdx) {
    const list = this.getActiveItems(), n = list.length; this.idx = ((Math.round(targetIdx) % n) + n) % n;
    if (!this.multi) this.onChange(list[this.idx], this.selected);
    else if (this.selected.size <= 1) { this.selected.clear(); this.setEmpty(false); const cur = list[this.idx]; if (cur && cur.val !== "ALL") this.selected.add(cur.val); this.onChange(cur, this.selected); }
    const btn = document.getElementById("mobileFilterToggle"), drawer = document.getElementById("typeDial")?.closest(".dial-group")?.parentElement;
    if (btn) { const tot = [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource].reduce((a, s) => a + s.size, 0) + state.empty.size; btn.dataset.badge = tot > 0 ? `⚙ 篩選 (${tot})` : "⚙ 篩選"; btn.classList.toggle("has-active", tot > 0); if (drawer?.classList.contains("sb-drawer-closed")) btn.innerHTML = btn.dataset.badge; }
  }
  animateTo(targetPos) {
    cancelAnimationFrame(this.raf);
    const tick = () => { const d = targetPos - this.pos; if (Math.abs(d) < 0.005) { this.pos = targetPos; this.renderFrames(); this.commitIndex(this.pos); return; } this.pos += d * 0.24; this.renderFrames(); this.raf = requestAnimationFrame(tick); };
    this.raf = requestAnimationFrame(tick);
  }
  bind() {
    const g = this.el.closest(".dial-group") || this.el; let sx = 0, lx = 0, lt = 0, vel = 0, pid = null;
    g.addEventListener("pointerdown", e => { if (e.button && e.button !== 0) return; cancelAnimationFrame(this.raf); this.dragging = true; this.moved = false; pid = e.pointerId; sx = lx = e.clientX; lt = performance.now(); vel = 0; });
    window.addEventListener("pointermove", e => { if (!this.dragging || (pid !== null && e.pointerId !== pid)) return; const now = performance.now(), dx = e.clientX - lx, dt = Math.max(1, now - lt), st = this.getStep(); if (Math.abs(e.clientX - sx) > 5) this.moved = true; this.pos -= dx / st; vel = (dx / dt) / st; lx = e.clientX; lt = now; this.renderFrames(); });
    const endDrag = e => {
      if (!this.dragging || (pid !== null && e.pointerId !== undefined && e.pointerId !== pid)) return;
      this.dragging = false; pid = null;
      if (!this.moved) { const it = e.target?.closest?.(".dial-item"); if (it && it.dataset.offset !== "0") this.animateTo(Math.round(this.pos) + Number(it.dataset.offset)); else openDialPopover(this); return; }
      this.animateTo(Math.round(this.pos + Math.max(-2.5, Math.min(2.5, -vel * 120))));
    };
    window.addEventListener("pointerup", endDrag);
    window.addEventListener("pointercancel", () => { if (this.dragging) { this.dragging = false; pid = null; this.animateTo(Math.round(this.pos)); } });
  }
  render() {
    const list = this.getActiveItems();
    if (this.multi && this.selected.size >= list.length - 1 && list.length > 2) { this.selected.clear(); this.setEmpty(false); this.idx = 0; }
    if (this.idx >= list.length) this.idx = 0;
    this.pos = this.idx;
    if (this.lblEl && this.multi) this.lblEl.textContent = this.selected.size > 0 ? `${this.baseTitle} (${this.selected.size})` : (this.userEmpty ? `${this.baseTitle} (0)` : this.baseTitle);
    this.renderFrames();
  }
  renderFrames() {
    if (!this.el) return;
    if (this.userEmpty) { this.el.innerHTML = `<div class="dial-center-frame"></div><div class="dial-track"><div class="dial-item" data-offset="0" style="opacity:.45;color:#94A3B8">-</div></div>`; return; }
    const list = this.getActiveItems(), n = list.length, cIdx = Math.round(this.pos), frac = this.pos - cIdx, st = this.getStep(), span = this.compactStep ? 3 : 2; let html = `<div class="dial-center-frame"></div><div class="dial-track">`;
    for (let o = -span; o <= span; o++) {
      const it = list[(((cIdx + o) % n) + n) % n], dist = o - frac, absD = Math.abs(dist), isC = absD < 0.35;
      const dot = it.color ? `<span class="dot" style="background:${it.color}"></span>` : "", extra = (this.multi && this.selected.size > 1 && isC) ? `<span class="multi-dot"></span>` : "";
      const op = isC ? 1 : (this.compactStep ? Math.max(0.28, 0.72 - absD * 0.16) : Math.max(0, 0.22 - absD * 0.14));
      html += `<div class="dial-item" data-offset="${o}" style="transform:translate3d(${(dist * st).toFixed(1)}px,0,0) scale(${Math.max(0.78, 1 - absD * 0.12).toFixed(3)});opacity:${op.toFixed(2)};color:${isC ? "#F8FAFC" : "#94A3B8"}">${dot}${it.label}${extra}</div>`;
    }
    this.el.innerHTML = html + `</div>`;
  }
}
// ==================== [2/8] 1:1 跟手滾輪引擎結束 ====================


// ==================== [3/8] 毛玻璃多選浮層與 SCHEMA_58 全 58 欄分類排序滾輪 ====================
const popEl = document.getElementById("dialPopover");
function openDialPopover(dial, forceKeep = false) {
  if (!popEl || !dial) return;
  if (!forceKeep && ACTIVE_DIAL === dial && popEl.classList.contains("open")) { popEl.classList.remove("open"); return; }
  ACTIVE_DIAL = dial;
  const r = dial.el.getBoundingClientRect(), isSort = dial.el.id === "sortDial", boxW = Math.min(window.innerWidth - 16, isSort ? 420 : 340);
  popEl.style.width = `${boxW}px`; popEl.style.maxWidth = "calc(100vw - 16px)"; popEl.style.boxSizing = "border-box";
  popEl.style.left = `${Math.min(window.innerWidth - boxW - 8, Math.max(8, isSort ? r.right - boxW + 60 : r.left))}px`; popEl.style.top = `${r.bottom + 6}px`;
  const activeList = dial.getActiveItems();
  const allOn = dial.multi && !dial.userEmpty && (dial.selected.size === 0 || dial.selected.size >= activeList.length - 1);
  const chipHtml = (it, i, compact = false) => {
    const isOff = dial.multi && state.cascade && dial.validVals && it.val !== "ALL" && !dial.validVals.has(it.val) && !dial.selected.has(it.val);
    const act = !isOff && (dial.multi ? (it.val === "ALL" ? allOn : (allOn || dial.selected.has(it.val))) : dial.idx === i), dot = it.color ? `<span class="dot" style="background:${it.color}"></span>` : "";
    const st = compact ? "width:100%;height:30px;min-height:30px;max-height:30px;display:flex;align-items:center;justify-content:center;padding:0 4px;font-size:.72rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;box-sizing:border-box" : "";
    return `<button type="button" class="pop-chip ${act ? "active" : ""} ${isOff ? "disabled-opt" : ""}" style="${st}" data-i="${i}">${dot}${it.full || it.label}</button>`;
  };
  if (isSort) {
    const sec = (g, title, c) => `<div style="margin-bottom:6px"><div style="font-size:.7rem;color:${c};font-weight:700;margin:0 0 4px 2px">${title}</div><div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px">${dial.items.map((it, i) => it.grp === g ? chipHtml(it, i, true) : "").join("")}</div></div>`;
    popEl.innerHTML = `<div style="max-height:68vh;overflow-y:auto;width:100%;padding-right:2px">${sec("BENCH", "跑分與 AI 算力 (9)", "#34D399")}${sec("ARCH", "核心架構與快取 (21)", "var(--intel)")}${sec("MEM", "記憶體與繪圖核心 (14)", "var(--nv)")}${sec("PWR", "封裝、PCIe 與功耗 (10)", "#F59E0B")}${sec("SRC", "資料來源標記 (4)", "#A78BFA")}</div>`;
  } else if (dial.el.id === "socketDial") {
    const col = (g, title, c) => `<div style="display:flex;flex-direction:column;gap:5px;min-width:0"><span style="font-size:.7rem;color:${c};font-weight:700">${title}</span>${dial.items.map((it, i) => it.grp === g ? chipHtml(it, i, true) : "").join("")}</div>`;
    popEl.innerHTML = `<div style="width:100%">${chipHtml(dial.items[0], 0)}</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%;margin-top:2px">${col("Intel", "Intel (新 → 舊)", "var(--intel)")}${col("AMD", "AMD (新 → 舊)", "var(--amd)")}</div>`;
  } else popEl.innerHTML = dial.items.map((it, i) => chipHtml(it, i)).join("");
  popEl.querySelectorAll(".pop-chip").forEach(btn => btn.onclick = e => {
    e.stopPropagation(); const i = Number(btn.dataset.i), it = dial.items[i], curList = dial.getActiveItems(), wasAll = !dial.userEmpty && (dial.selected.size === 0 || dial.selected.size >= curList.length - 1);
    if (!dial.multi) { dial.idx = i; dial.onChange(it); dial.render(); popEl.classList.remove("open"); return; }
    if (it.val === "ALL") { dial.selected.clear(); dial.setEmpty(false); dial.idx = 0; }
    else { if (wasAll) curList.forEach(x => { if (x.val !== "ALL") dial.selected.add(x.val); }); dial.selected.has(it.val) ? dial.selected.delete(it.val) : dial.selected.add(it.val); const newList = dial.getActiveItems(); if (dial.selected.size >= newList.length - 1 && newList.length > 2) { dial.selected.clear(); dial.setEmpty(false); dial.idx = 0; } else if (dial.selected.size === 0) { dial.setEmpty(true); dial.idx = 0; } else { dial.setEmpty(false); dial.idx = Math.max(0, newList.findIndex(x => dial.selected.has(x.val))); } }
    dial.render(); dial.onChange(it, dial.selected); openDialPopover(dial, true);
  });
  popEl.classList.add("open");
}
document.addEventListener("click", e => { if (popEl && !e.target.closest(".dial-group") && !e.target.closest("#dialPopover")) popEl.classList.remove("open"); });
const SORT_ITEMS = [
  { val: "cpu", label: "CPU 多核", grp: "BENCH" }, { val: "cpusingle", label: "CPU 單核", grp: "BENCH" }, { val: "gpu", label: "GPU 分數", grp: "BENCH" }, { val: "npu", label: "AI TOPS", grp: "BENCH" }, { val: "ai8", label: "Q3.5 9B", grp: "BENCH" }, { val: "ai70", label: "Q4 35BA3B", grp: "BENCH" }, { val: "ai32", label: "G 26B A4B", grp: "BENCH" }, { val: "ai14", label: "G 31B", grp: "BENCH" }, { val: "aisrc", label: "AI 來源數", grp: "BENCH" },
  { val: "name", label: "型號名稱", grp: "ARCH" }, { val: "type", label: "類型", grp: "ARCH" }, { val: "brand", label: "品牌", grp: "ARCH" }, { val: "series", label: "系列", grp: "ARCH" }, { val: "platform", label: "平台", grp: "ARCH" }, { val: "arch", label: "微架構", grp: "ARCH" }, { val: "isa", label: "指令集", grp: "ARCH" }, { val: "codename", label: "研發代號", grp: "ARCH" }, { val: "die1", label: "主晶片拓撲", grp: "ARCH" }, { val: "die2", label: "次晶片拓撲", grp: "ARCH" }, { val: "cores", label: "總核心數", grp: "ARCH" }, { val: "pcores", label: "P-Core 數", grp: "ARCH" }, { val: "ecores", label: "E-Core 數", grp: "ARCH" }, { val: "lpcores", label: "LP-Core 數", grp: "ARCH" }, { val: "corelayout", label: "異構配置", grp: "ARCH" }, { val: "threads", label: "執行緒數", grp: "ARCH" }, { val: "boost", label: "CPU 加速時脈", grp: "ARCH" }, { val: "baseclk", label: "CPU 基礎時脈", grp: "ARCH" }, { val: "l1", label: "L1 快取", grp: "ARCH" }, { val: "l2", label: "L2 快取", grp: "ARCH" }, { val: "l3", label: "L3 快取", grp: "ARCH" },
  { val: "maxram", label: "最大 RAM", grp: "MEM" }, { val: "memch", label: "記憶體通道", grp: "MEM" }, { val: "memtype", label: "主記憶體類型", grp: "MEM" }, { val: "memspeed", label: "主記憶體速率", grp: "MEM" }, { val: "memtype2", label: "次記憶體類型", grp: "MEM" }, { val: "memspeed2", label: "次記憶體速率", grp: "MEM" }, { val: "bus", label: "匯流排位寬", grp: "MEM" }, { val: "bw", label: "記憶體頻寬", grp: "MEM" }, { val: "vram", label: "顯存 VRAM", grp: "MEM" }, { val: "hasigpu", label: "內顯有無", grp: "MEM" }, { val: "igpumodel", label: "內顯型號", grp: "MEM" }, { val: "igpucores", label: "繪圖核心數", grp: "MEM" }, { val: "igpuclk", label: "繪圖基礎時脈", grp: "MEM" }, { val: "igpumax", label: "繪圖加速時脈", grp: "MEM" },
  { val: "socket", label: "插槽", grp: "PWR" }, { val: "process", label: "製程", grp: "PWR" }, { val: "pcie", label: "主 PCIe", grp: "PWR" }, { val: "pcie2", label: "次 PCIe", grp: "PWR" }, { val: "pcielanes", label: "PCIe 通道", grp: "PWR" }, { val: "tdp", label: "基礎 TDP", grp: "PWR" }, { val: "maxpwr", label: "最高睿頻功耗", grp: "PWR" }, { val: "tjmax", label: "TjMax 溫度", grp: "PWR" }, { val: "unlocked", label: "不鎖頻", grp: "PWR" }, { val: "launch", label: "發布日期", grp: "PWR" },
  { val: "srcgh", label: "GitHub 來源", grp: "SRC" }, { val: "srcwp", label: "Wikipedia 來源", grp: "SRC" }, { val: "srcob", label: "OpenBench 來源", grp: "SRC" }, { val: "srcbl", label: "Blender 來源", grp: "SRC" }
];
const sortDial = new DialWheel(document.getElementById("sortDial"), SORT_ITEMS, { idx: 0, onChange: it => { state.sort = it.val; state.dir = ["name", "type", "brand", "series", "platform", "arch", "isa", "codename", "die1", "die2", "corelayout", "memtype", "memtype2", "igpumodel", "socket", "pcie", "pcie2", "unlocked", "launch"].includes(it.val) ? 1 : -1; syncSortBubble(); applyFilter(); } });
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

// ==================== [4/8] 複合條件過濾、動態連動計算與 SCHEMA_58 全 58 維度排序引擎 ====================
const memTokens = d => [d.memory_type, d.memory_type2].filter(Boolean).join(" ").toUpperCase().split(/[^A-Z0-9]+/).filter(Boolean);
const getIsaTag = d => d.isa || (d.type === "GPU" ? "GPU" : "x86-64");
function toggleTagFilter(raw) {
  const tok = String(raw || "").replace(/[®™()]/g, "").trim(), inp = document.getElementById("searchInput"); if (!tok || !inp) return;
  const parts = state.q.split(".").map(s => s.trim()).filter(Boolean), idx = parts.findIndex(p => p.toLowerCase() === tok.toLowerCase());
  if (idx >= 0) parts.splice(idx, 1); else parts.push(tok);
  inp.value = state.q = parts.join("."); applyFilter();
}
function matchItem(d, skipKey = "") {
  const rawGroups = [...state.chips, ...state.q.split(/[,，、]/)].map(g => g.trim().toLowerCase()).filter(Boolean);
  if (skipKey !== "typeDial" && state.type.size && !state.type.has(d.type)) return false;
  if (skipKey !== "brandDial" && state.brand.size && !state.brand.has(d.brand)) return false;
  if (skipKey !== "platDial" && state.plat.size && ![...state.plat].some(x => (d.platform || "").includes(x))) return false;
  if (skipKey !== "srcDial" && state.src.size && ![...state.src].some(k => Boolean(d[k]))) return false;
  if (skipKey !== "socketDial" && state.socket.size && (d.type !== "CPU" || ![...state.socket].some(s => (d.socket || "").toUpperCase().includes(s)))) return false;
  if (skipKey !== "igpuDial" && state.igpu.size && (d.type !== "CPU" || !state.igpu.has((d.has_igpu || d.igpu_model) ? "YES" : "NO"))) return false;
  if (skipKey !== "isaDial" && state.isa.size && !state.isa.has(getIsaTag(d))) return false;
  if (skipKey !== "aiSourceDial" && state.aiSource.size > 0 && ![...state.aiSource].some(src => d.ai_sources && d.ai_sources[src])) return false;
  const mTokens = memTokens(d);
  if (skipKey !== "ramDial" && state.ram.size && ![...state.ram].some(r => mTokens.some(t => t === r || (r === "LPDDR5" && t === "LPDDR5X") || (r === "GDDR6" && t === "GDDR6X") || (r === "HBM" && t.startsWith("HBM"))))) return false;
  if (rawGroups.length) {
    const nameStr = String(d.name || "").toLowerCase();
    const fullBlob = [d.name, d.series, d.architecture, d.isa, d.codename, d.die_layout, d.die_layout2, d.core_layout, d.socket, d.igpu_model, d.igpu_cores, d.memory_type, d.max_memory_speed, d.memory_type2, d.max_memory_speed2, d.bandwidth, fmtCapStr(d.vram), fmtCapStr(d.max_ram), d.bus_width, d.pcie, d.pcie2, d.tdp, d.max_turbo_power, d.tjmax, d.process, d.l3_cache, d.npu_ai, d.launch_date, d.platform, d.brand, ...mTokens].join(" ").replace(/[®™]/g, "").toLowerCase();
    const matches = rawGroups.some(g => {
      const terms = g.replace(/\b(\d)\.(\d{1,2})\b/g, "$1\0$2").split(".").map(s => s.replace(/\0/g, ".").replace(/[®™]/g, "").trim()).filter(Boolean);
      // 優先檢查型號名稱（最精確）
      if (terms.every(t => nameStr.includes(t))) return true;
      // 其次檢查完整欄位組合
      return terms.every(t => fullBlob.includes(t));
    });
    if (!matches) return false;
  }
  return true;
}
function updateCascadeOptions() {
  if (!state.cascade) { filterDials.forEach(d => { d.validVals = null; d.render(); }); return; }
  const testers = {
    typeDial: (d, v) => d.type === v, brandDial: (d, v) => d.brand === v, platDial: (d, v) => (d.platform || "").includes(v),
    srcDial: (d, v) => Boolean(d[v]), igpuDial: (d, v) => d.type === "CPU" && ((d.has_igpu || d.igpu_model) ? "YES" : "NO") === v,
    socketDial: (d, v) => d.type === "CPU" && (d.socket || "").toUpperCase().includes(v), isaDial: (d, v) => getIsaTag(d) === v,
    aiSourceDial: (d, v) => Boolean(d.ai_sources && d.ai_sources[v]),
    ramDial: (d, v) => memTokens(d).some(t => t === v || (v === "LPDDR5" && t === "LPDDR5X") || (v === "GDDR6" && t === "GDDR6X") || (v === "HBM" && t.startsWith("HBM")))
  };
  filterDials.forEach(dial => {
    const id = dial.el?.id, fn = testers[id]; if (!fn) return;
    const pool = ALL_DATA.filter(d => matchItem(d, id)), ok = new Set();
    dial.items.forEach(it => { if (it.val !== "ALL" && pool.some(d => fn(d, it.val))) ok.add(it.val); });
    dial.validVals = ok; dial.render();
  });
}
function applyFilter() {
  updateCascadeOptions();
  const selNames = new Set(SELECTED.map(x => x.name));
  if (state.empty.size > 0) { FILTERED = [...SELECTED]; SHOWN = 36; renderCards(); return; }
  const matched = ALL_DATA.filter(d => !selNames.has(d.name) && matchItem(d));
  const getters = {
    cpu: d => numVal(d.cpu_score), cpusingle: d => numVal(d.cpu_single_score), gpu: d => numVal(d.gpu_score), npu: d => numVal(d.npu_ai), ai8: d => numVal(d.ai_q4_8b), ai14: d => numVal(d.ai_q4_14b), ai32: d => numVal(d.ai_q4_32b), ai70: d => numVal(d.ai_q4_70b), aisrc: d => d.ai_sources ? Object.keys(d.ai_sources).length : 0,
    name: d => d.name, type: d => d.type, brand: d => d.brand, series: d => d.series, platform: d => d.platform, arch: d => d.architecture, isa: d => getIsaTag(d), codename: d => d.codename, die1: d => d.die_layout, die2: d => d.die_layout2, cores: d => d.cores || 0, pcores: d => d.p_cores || 0, ecores: d => d.e_cores || 0, lpcores: d => d.lp_cores || 0, corelayout: d => d.core_layout, threads: d => d.threads || 0, boost: d => numVal(d.boost_clock), baseclk: d => numVal(d.base_clock), l1: d => cacheMB(d.l1_cache), l2: d => cacheMB(d.l2_cache), l3: d => cacheMB(d.l3_cache),
    maxram: d => cacheMB(d.max_ram), memch: d => numVal(d.memory_channels), memtype: d => d.memory_type, memspeed: d => numVal(d.max_memory_speed), memtype2: d => d.memory_type2, memspeed2: d => numVal(d.max_memory_speed2), bus: d => numVal(d.bus_width), bw: d => (numVal(d.bandwidth) || estBW(d)), vram: d => cacheMB(d.vram), hasigpu: d => (d.has_igpu || d.igpu_model) ? 1 : 0, igpumodel: d => d.igpu_model, igpucores: d => numVal(d.igpu_cores), igpuclk: d => numVal(d.igpu_clock), igpumax: d => numVal(d.igpu_maxclock),
    socket: d => d.socket, process: d => numVal(d.process) ? -numVal(d.process) : -9999, pcie: d => d.pcie, pcie2: d => d.pcie2, pcielanes: d => numVal(d.pcie_lanes), tdp: d => numVal(d.tdp), maxpwr: d => numVal(d.max_turbo_power), tjmax: d => numVal(d.tjmax), unlocked: d => d.unlocked, launch: d => d.launch_date,
    srcgh: d => d.source_github ? 1 : 0, srcwp: d => d.source_wikipedia ? 1 : 0, srcob: d => d.source_openbenchmarking ? 1 : 0, srcbl: d => d.source_blender ? 1 : 0
  };
  const fn = getters[state.sort] || getters.cpu;
  matched.sort((a, b) => {
    const va = fn(a), vb = fn(b);
    return (typeof va === "string" || typeof vb === "string") ? state.dir * String(va || "zzz").localeCompare(String(vb || "zzz")) : (state.dir === -1 ? vb - va : va - vb);
  });
  FILTERED = [...SELECTED, ...matched];
  SHOWN = 36; renderCards();
}
// ==================== [4/8] 複合條件過濾與動態連動引擎結束 ====================

// ==================== [5/8] 儀錶盤卡片渲染（SCHEMA_58 16格獨立原子標籤與雙端對齊） ====================
function cardHTML(d, idx) {
  const isSel = SELECTED.some(x => x.name === d.name), isGpu = d.type === "GPU", noSpec = !d.cores && !d.boost_clock && !d.base_clock && !d.igpu_cores && !d.igpu_maxclock, qParts = state.q.toLowerCase().split(".").map(s => s.trim());
  const isOn = t => qParts.includes(String(t || "").replace(/[®™()]/g, "").trim().toLowerCase()) ? "on" : "", mkTag = (txt, cls, filterVal) => txt ? `<span class="${cls} clk-tag ${isOn(filterVal || txt)}" title="${filterVal || txt}" onclick="toggleTagFilter('${String(filterVal || txt).replace(/'/g, "\\'")}')">${txt}</span>` : `<span class="${cls} empty-tag">-</span>`;
  const layoutBadge = d.core_layout ? ` (${d.core_layout})` : "";
  const coreLines = isGpu
    ? `<div class="metric-val tnum">${d.igpu_cores || "-"}</div>${d.vram ? `<div class="metric-val tnum" style="color:#93C5FD">${fmtCapStr(d.vram)}</div>` : ""}`
    : (noSpec
      ? `<div class="metric-val tnum">待補全 / OEM 規格</div><div class="metric-val tnum">-</div>`
      : `<div class="metric-val tnum"><span class="spec-k">核心:</span>${d.cores ? d.cores + "核" + layoutBadge : "-"}</div><div class="metric-val tnum"><span class="spec-k">線程:</span>${d.threads ? d.threads + "線程" : "-"}</div>`);
  const cBase = isGpu ? d.igpu_clock : d.base_clock, cMax = isGpu ? d.igpu_maxclock : d.boost_clock, maxLbl = isGpu ? "最高:" : "加速:";
  const clkLines = (!isGpu && noSpec) ? "" : [
    cBase ? `<div class="metric-val tnum"><span class="spec-k">基礎:</span>${cBase}</div>` : "",
    cMax ? `<div class="metric-val tnum"><span class="spec-k">${maxLbl}</span>${cMax}</div>` : "",
    (!cBase && !cMax) ? `<div class="metric-val tnum">-</div>` : ""
  ].join("");
  const igClkLines = [
    d.igpu_clock ? `<div class="metric-val tnum"><span class="spec-k">基礎:</span>${d.igpu_clock}</div>` : "",
    d.igpu_maxclock ? `<div class="metric-val tnum"><span class="spec-k">最高:</span>${d.igpu_maxclock}</div>` : ""
  ].join("");
  const dieStr = [d.die_layout, d.die_layout2].filter(Boolean).join(" + ") || null;
  const rawLane = String(d.pcie_lanes || "").trim();
  const laneTxt = rawLane ? (rawLane.startsWith("[") ? `[x${rawLane.slice(1, -1)}]` : `x${rawLane}`) : "";
  const p1 = String(d.pcie || "").trim(), p2 = String(d.pcie2 || "").replace(/^PCIe\s*/i, "").trim();
  const pcieVer = p1 ? (p2 ? `${p1}/${p2}` : p1) : (p2 ? `PCIe ${p2}` : "");
  const pcieStr = pcieVer ? `${pcieVer}${laneTxt ? " " + laneTxt : ""}` : (laneTxt || null);
  const capTag = d.vram ? `VRAM:${fmtCapStr(d.vram)}` : (d.max_ram ? `Max:${fmtCapStr(d.max_ram)}` : null);
  const memTypeTag = [d.memory_type, d.memory_type2].filter(Boolean).join(" / ") || null;
  const sp1 = String(d.max_memory_speed || "").trim(), sp2 = String(d.max_memory_speed2 || "").trim();
  const memSpdTag = (sp1 && sp2) ? `${sp1.replace(/\s*MT\/s/i, "")}/${sp2}` : (sp1 || sp2 || null);
  const chBusTag = [d.memory_channels ? `${d.memory_channels}ch` : null, d.bus_width].filter(Boolean).join(" · ") || null;
  const pw1 = String(d.tdp || "").replace(/\s*W$/i, "").trim(), pw2 = String(d.max_turbo_power || "").replace(/\s*W$/i, "").trim();
  const pwrStr = (pw1 && pw2) ? `${pw1}/${pw2}W` : (pw1 ? `${pw1}W` : (pw2 ? `${pw2}W` : null));
  const thermOc = [d.tjmax || null, d.unlocked === "Yes" ? "不鎖頻" : (d.unlocked === "No" ? "鎖頻" : null)].filter(Boolean).join(" · ") || null;
  const tagSlots = [
    getIsaTag(d), d.codename, pcieStr, d.launch_date,
    d.socket, d.architecture, dieStr, d.process,
    capTag, memTypeTag, memSpdTag, chBusTag,
    pwrStr, thermOc, d.npu_ai, d.bandwidth
  ];
  const cN = numVal(d.cpu_score), sN = numVal(d.cpu_single_score), gN = numVal(d.gpu_score), barM = scorePct(cN, "cpu"), barS = scorePct(sN, "single"), barG = scorePct(gN, "gpu");
  const mkBar = (w) => {
    // 漸變色彩：紅(0%) → 橙(25%) → 紫(50%) → 藍(75%) → 綠(100%)
    const hue = w * 1.2; // 0-120 (紅到綠)
    const sat = 85 + w * 0.1;
    const light = 55 + w * 0.1;
    const col = `hsl(${hue},${sat}%,${light}%)`;
    return `<div style="width:100%;height:2.5px;background:#1e293b;border-radius:2px;margin:3px 0 4px;overflow:hidden"><div style="height:100%;width:${w}%;background:${col};box-shadow:0 0 ${w > 75 ? 8 : 4}px hsla(${hue},${sat}%,${light}%,.5)"></div></div>`;
  };
  const scoreCol = isGpu
    ? `<div class="score-col"><div class="metric-lbl" style="text-align:left">GPU 分數</div><div class="metric-val tnum score-line" style="color:#475569"><span>CPU:</span><span>-</span></div><div class="metric-val tnum score-line" style="margin-top:4px;${scoreTier(gN, "gpu")}"><span>GPU:</span><span>${fmtScore(d.gpu_score)}</span></div>${gN > 0 ? mkBar(barG) : ""}</div>`
    : `<div class="score-col"><div class="metric-lbl" style="text-align:left">CPU 分數</div><div class="metric-val tnum score-line" style="${scoreTier(cN, "cpu")}"><span>多核:</span><span>${fmtScore(d.cpu_score)}</span></div>${cN > 0 ? mkBar(barM) : ""}<div class="metric-val tnum score-line" style="${scoreTier(sN, "single")}"><span>單核:</span><span>${fmtScore(d.cpu_single_score)}</span></div>${sN > 0 ? mkBar(barS) : ""}</div>`;
  const hasCpuIgpu = !isGpu && Boolean(d.has_igpu || d.igpu_model);
  const igRow = isGpu ? "" : `<div class="ig-box"><div class="ig-left"><div class="ig-head"><span class="metric-lbl">內顯:</span><div class="ig-col"><div class="metric-val tnum" style="font-weight:600;color:${hasCpuIgpu ? "#CBD5E1" : "#64748b"}">${hasCpuIgpu ? (d.igpu_model || "有") : "無"}</div>${hasCpuIgpu && d.igpu_cores ? `<div class="metric-val tnum">${d.igpu_cores}</div>` : ""}</div></div>${hasCpuIgpu ? igClkLines : ""}</div><div class="score-col"><div class="metric-val tnum score-line" style="font-size:12px;font-weight:600;${scoreTier(gN, "gpu")}"><span>GPU:</span><span>${fmtScore(d.gpu_score)}</span></div>${gN > 0 ? mkBar(barG, isTopTier(gN, "gpu")) : ""}</div></div>`;
  const aiCell = (lbl, raw, slotKey) => {
    let displayVal = raw || (d.ai_sources && Object.values(d.ai_sources).find(x => x?.[slotKey])?.[slotKey]);
    if (state.aiSource.size > 0 && d.ai_sources) { for (const k of state.aiSource) if (d.ai_sources[k]?.[slotKey]) { displayVal = d.ai_sources[k][slotKey]; break; } }
    const s = String(displayVal || "").trim(), n = numVal(s), col = aiTier(n), numTxt = s.startsWith("(") ? `(${n.toFixed(1)})` : n.toFixed(1), val = n > 0 ? `<span class="tnum" style="font-size:13px;font-weight:700;color:${col}">${numTxt}</span><span style="font-size:9px;color:#64748b;margin-left:1px">t/s</span>` : `<span style="color:#475569">-</span>`;
    return `<div class="ai-chip"><span class="ai-chip-name" style="color:#64748b">${lbl}</span><div class="ai-chip-val">${val}</div></div>`;
  };
  const srcSlots = [["GitHub", "source_github", "GitHub"], ["Wikipedia", "source_wikipedia", "Wikipedia"], ["OpenBench", "source_openbenchmarking", "OpenBenchmarking"], ["Blender", "source_blender", "Blender"]].map(([lbl, key, raw]) => d[key] ? mkTag(lbl, "badge", raw) : `<span class="badge empty-tag">-</span>`).join("");
  return `<article class="hw-card ${isSel ? "selected" : ""}"><div><div class="card-top"><div style="flex:1;min-width:0;overflow:hidden"><div class="badges badge-row-4"><span class="badge clk-tag ${isOn(d.type)}" onclick="toggleTagFilter('${d.type}')">${d.type || "-"}</span><span class="badge clk-tag ${isOn(d.brand)}" style="${brandStyle(d.brand)}" onclick="toggleTagFilter('${d.brand}')">${d.brand || "-"}</span>${mkTag(d.series, "badge")}${mkTag(d.platform, "badge")}</div><div class="badges badge-row-4" style="margin-top:4px">${srcSlots}</div><h3 class="hw-title">${d.name}</h3></div><button class="cmp-btn ${isSel ? "active" : ""}" onclick="toggleCmp(${idx})">${isSel ? "✓ 已選" : "+ 對比"}</button></div><div class="metrics-box"><div><div class="metric-lbl">${isGpu ? "繪圖核心與時脈" : "核心數與時脈"}</div>${coreLines}${clkLines}</div><div class="cache-col"><div class="metric-lbl">快取層級</div><div class="metric-val tnum cache-row"><span class="cache-k">L1</span><span>${d.l1_cache || "-"}</span></div><div class="metric-val tnum cache-row"><span class="cache-k">L2</span><span>${d.l2_cache || "-"}</span></div><div class="metric-val tnum cache-row"><span class="cache-k">L3</span><span>${d.l3_cache || "-"}</span></div><div class="metric-val tnum cache-row"><span class="cache-k" style="width:auto;min-width:26px">PCIe</span><span>${laneTxt || "-"}</span></div></div>${scoreCol}${igRow}</div><div class="meta-tags">${tagSlots.map(t => mkTag(t, "meta-tag")).join("")}</div></div><div class="ai-strip">${aiCell("Q3.5 9B", d.ai_q4_8b, "ai_q4_8b")}${aiCell("Q4 35BA3B", d.ai_q4_70b, "ai_q4_70b")}${aiCell("G 26B A4B", d.ai_q4_32b, "ai_q4_32b")}${aiCell("G 31B", d.ai_q4_14b, "ai_q4_14b")}</div></article>`;
}
function renderCards() {
  const slice = FILTERED.slice(0, SHOWN);
  document.getElementById("cardsGrid").innerHTML = slice.map((d, i) => cardHTML(d, i)).join("");
  const mb = document.getElementById("moreBtn"); if (mb) mb.style.display = SHOWN < FILTERED.length ? "inline-block" : "none";
  document.getElementById("statusPill").textContent = `顯示 ${slice.length} / ${FILTERED.length} 筆 (總庫 ${ALL_DATA.length})`;
}
// ==================== [5/8] 儀錶盤卡片渲染結束 ====================


// ==================== [6/8] 比較艙 SCHEMA_58 獨立原子引擎與即時拖曳移動縮放 ====================
let CMP_OPEN = false, CMP_DIFF = false, CMP_CAT = "all", cmpDial = null;
const cmpScFmt = v => { const n = numVal(v); return n > 0 ? `<span class="tnum" style="${scoreTier(n)}">${fmtScore(v)}</span>` : `<span style="color:#475569">-</span>`; };
const cmpAiFmt = v => { const s = String(v || "").trim(), n = numVal(s); if (n <= 0) return `<span style="color:#475569">-</span>`; const numTxt = s.startsWith("(") ? `(${n.toFixed(1)})` : n.toFixed(1), warn = s.includes("需分載") ? `<span style="font-size:10px;color:#FB7185;margin-left:3px">需分載RAM</span>` : ""; return `<span class="tnum" style="font-weight:700;color:${aiTier(n)}">${numTxt}</span><span style="font-size:10px;color:#64748b;margin-left:2px">t/s</span>${warn}`; };
const CMP_GROUPS = {
  score: [
    ["OpenBench 多核 / 單核", d => `${cmpScFmt(d.cpu_score)} / ${cmpScFmt(d.cpu_single_score)}`, d => numVal(d.cpu_score), 1, "sc"],
    ["Blender 渲染", d => cmpScFmt(d.gpu_score), d => numVal(d.gpu_score), 1, "sc"],
    ["NPU / Tensor AI 算力", d => d.npu_ai || "-", d => numVal(d.npu_ai), 1, true],
    ["Q3.5 9B", d => cmpAiFmt(d.ai_q4_8b), d => numVal(d.ai_q4_8b), 1, true],
    ["Q4 35BA3B", d => cmpAiFmt(d.ai_q4_70b), d => numVal(d.ai_q4_70b), 1, true],
    ["G 26B A4B", d => cmpAiFmt(d.ai_q4_32b), d => numVal(d.ai_q4_32b), 1, true],
    ["G 31B", d => cmpAiFmt(d.ai_q4_14b), d => numVal(d.ai_q4_14b), 1, true]
  ],
  arch: [
    ["類型 / 平台 / 發布", d => `${d.type} · ${d.platform || "-"} · ${d.launch_date || "-"}`],
    ["微架構 / 指令集", d => `${d.architecture || "-"} / ${d.isa || "-"}`],
    ["研發代號 / 晶片拓撲", d => `${d.codename || "-"} · ${[d.die_layout, d.die_layout2].filter(Boolean).join(" + ") || "-"}`],
    ["CPU 核心 / 異構 / 線程", d => d.type === "CPU" ? `${d.cores || "-"}${d.core_layout ? " (" + d.core_layout + ")" : ""} / ${d.threads || "-"}` : "-", d => d.cores || 0, 1],
    ["CPU 加速 / 基礎時脈", d => d.type === "CPU" ? `${d.boost_clock || "-"} / ${d.base_clock || "-"}` : "-", d => numVal(d.boost_clock), 1],
    ["L1 / L2 / L3 快取", d => `${d.l1_cache || "-"} / ${d.l2_cache || "-"} / ${d.l3_cache || "-"}`, d => cacheMB(d.l3_cache), 1]
  ],
  mem: [
    ["插槽 / PCIe / 通道", d => `${d.socket || "-"} / ${[d.pcie, d.pcie2].filter(Boolean).join(" · ") || "-"} (${d.pcie_lanes ? d.pcie_lanes + "L" : "-"})`],
    ["最大支援 RAM / 通道", d => `${fmtCapStr(d.max_ram) || "-"} (${d.memory_channels ? d.memory_channels + "ch" : "-"})`, d => cacheMB(d.max_ram), 1],
    ["GPU 顯存容量 (VRAM)", d => fmtCapStr(d.vram) || "-", d => cacheMB(d.vram), 1],
    ["主記憶體 / 速率", d => `${d.memory_type || "-"} / ${d.max_memory_speed || "-"}`, d => numVal(d.max_memory_speed), 1],
    ["次記憶體 / 速率", d => d.memory_type2 ? `${d.memory_type2} / ${d.max_memory_speed2 || "-"}` : "-"],
    ["匯流排位寬 / 頻寬", d => `${d.bus_width || "-"} / ${d.bandwidth || "-"}`, d => numVal(d.bandwidth), 1, true]
  ],
  power: [
    ["基礎 TDP / 最高睿頻功耗", d => `${d.tdp || "-"} / ${d.max_turbo_power || "-"}`, d => numVal(d.tdp), -1],
    ["製程 / TjMax / 不鎖頻", d => `${d.process || "-"} / ${d.tjmax || "-"} / ${d.unlocked || "-"}`],
    ["內顯型號", d => d.type === "CPU" ? ((d.has_igpu || d.igpu_model) ? (d.igpu_model || "有") : "無") : "獨立顯示卡"],
    ["繪圖核心數 (iGPU/GPU)", d => d.igpu_cores || "-", d => numVal(d.igpu_cores), 1],
    ["繪圖基礎 / 加速時脈", d => (d.igpu_clock || d.igpu_maxclock) ? `${d.igpu_clock || "-"} / ${d.igpu_maxclock || "-"}` : "-", d => numVal(d.igpu_maxclock || d.igpu_clock), 1]
  ]
};
CMP_GROUPS.all = [...CMP_GROUPS.score, ...CMP_GROUPS.arch, ...CMP_GROUPS.mem, ...CMP_GROUPS.power];
function toggleCmp(idx) {
  const item = FILTERED[idx]; if (!item) return;
  const pos = SELECTED.findIndex(x => x.name === item.name);
  if (pos >= 0) SELECTED.splice(pos, 1); else if (SELECTED.length < 4) SELECTED.push(item);
  applyFilter(); renderCompare();
}
function resetDockInlineRect(dock) {
  ["--dock-l", "--dock-r", "--dock-t", "--dock-w", "--dock-h"].forEach(k => dock.style.removeProperty(k));
}
function clampDockToViewport(dock) {
  if (!dock || !CMP_OPEN || dock.style.display === "none") return;
  if (window.innerWidth <= 768) { resetDockInlineRect(dock); return; }
  const pad = 8, vw = window.innerWidth, vh = window.innerHeight, r = dock.getBoundingClientRect();
  const w = Math.min(vw - pad * 2, Math.max(320, r.width)), h = Math.min(vh - pad * 2, Math.max(240, r.height));
  if (r.width > vw - pad * 2) dock.style.setProperty("--dock-w", `${w}px`);
  if (r.height > vh - pad * 2) dock.style.setProperty("--dock-h", `${h}px`);
  if (dock.style.getPropertyValue("--dock-l") || r.left < pad || r.right > vw - pad) {
    dock.style.setProperty("--dock-r", "auto");
    dock.style.setProperty("--dock-l", `${Math.min(vw - w - pad, Math.max(pad, r.left))}px`);
  }
  if (dock.style.getPropertyValue("--dock-t") || r.top < pad || r.bottom > vh - pad) {
    dock.style.setProperty("--dock-t", `${Math.min(vh - h - pad, Math.max(pad, r.top))}px`);
  }
}
window.addEventListener("resize", () => clampDockToViewport(document.getElementById("compareDock")));
function bindDockMoveResize(dock) {
  if (window.innerWidth <= 768) { resetDockInlineRect(dock); return; }
  clampDockToViewport(dock);
  const hdr = dock.querySelector(".dock-header"), pad = 8;
  const startDrag = (e, mode, dir = "") => {
    if (e.pointerType === "touch" || window.innerWidth <= 768) return;
    if (mode === "move" && e.target.closest("button")) return;
    e.preventDefault();
    const r = dock.getBoundingClientRect(), ox = e.clientX - r.left, oy = e.clientY - r.top;
    const minW = Math.min(window.innerWidth - pad * 2, 340), minH = Math.min(window.innerHeight - pad * 2, 260);
    const onMove = ev => {
      const vw = window.innerWidth, vh = window.innerHeight;
      dock.style.setProperty("--dock-r", "auto");
      if (mode === "move") {
        const curW = dock.offsetWidth || r.width, curH = dock.offsetHeight || r.height;
        dock.style.setProperty("--dock-l", `${Math.min(Math.max(pad, vw - curW - pad), Math.max(pad, ev.clientX - ox))}px`);
        dock.style.setProperty("--dock-t", `${Math.min(Math.max(pad, vh - curH - pad), Math.max(pad, ev.clientY - oy))}px`);
      }
      if (dir === "l") {
        const rightEdge = Math.min(vw - pad, r.right), nl = Math.min(rightEdge - minW, Math.max(pad, ev.clientX));
        dock.style.setProperty("--dock-l", `${nl}px`);
        dock.style.setProperty("--dock-w", `${rightEdge - nl}px`);
      }
      if (dir === "r") {
        const leftEdge = Math.max(pad, r.left), nw = Math.min(vw - leftEdge - pad, Math.max(minW, ev.clientX - leftEdge));
        dock.style.setProperty("--dock-l", `${leftEdge}px`);
        dock.style.setProperty("--dock-w", `${nw}px`);
      }
      if (dir === "t") {
        const bottomEdge = Math.min(vh - pad, r.bottom), nt = Math.min(bottomEdge - minH, Math.max(pad, ev.clientY));
        dock.style.setProperty("--dock-t", `${nt}px`);
        dock.style.setProperty("--dock-h", `${bottomEdge - nt}px`);
      }
      if (dir === "b") {
        const topEdge = Math.max(pad, r.top), nh = Math.min(vh - topEdge - pad, Math.max(minH, ev.clientY - topEdge));
        dock.style.setProperty("--dock-t", `${topEdge}px`);
        dock.style.setProperty("--dock-h", `${nh}px`);
      }
    };
    const onUp = () => { window.removeEventListener("pointermove", onMove); window.removeEventListener("pointerup", onUp); clampDockToViewport(dock); };
    window.addEventListener("pointermove", onMove); window.addEventListener("pointerup", onUp);
  };
  if (hdr) hdr.onpointerdown = e => startDrag(e, "move");
  dock.querySelectorAll(".rz").forEach(el => el.onpointerdown = e => startDrag(e, "rz", el.dataset.dir));
}
// ==================== [6/8] 比較艙引擎結束 ====================

// ==================== [7/8] 右側收合比較艙渲染與純粹升降序按鈕綁定 ====================
function renderCompare() {
  const dock = document.getElementById("compareDock"); if (!dock) return;
  if (!SELECTED.length) { dock.style.display = "none"; CMP_OPEN = false; resetDockInlineRect(dock); return; }
  dock.style.display = "flex"; dock.className = CMP_OPEN ? "expanded" : "mini";
  if (!CMP_OPEN || window.innerWidth <= 768) resetDockInlineRect(dock);
  if (!CMP_OPEN) {
    dock.innerHTML = `<div style="display:flex;align-items:center;gap:8px"><button class="cmp-btn active" onclick="CMP_OPEN=true;renderCompare()">◀ 展開對比 (${SELECTED.length}/4)</button><button class="cmp-btn" onclick="SELECTED=[];applyFilter();renderCompare()">清空</button></div>`;
    return;
  }
  const rows = (CMP_GROUPS[CMP_CAT] || CMP_GROUPS.all).filter(r => !CMP_DIFF || SELECTED.length < 2 || new Set(SELECTED.map(s => r[1](s))).size > 1);
  const body = rows.map(([k, fn, numFn, dir, bar]) => {
    const vals = numFn ? SELECTED.map(numFn) : [], best = numFn && SELECTED.length > 1 ? (dir === -1 ? Math.min(...vals.filter(v => v > 0)) : Math.max(...vals)) : 0, maxV = bar ? Math.max(...vals, 1) : 1, isGpuRow = k.includes("Blender");
    return `<tr><td>${k}</td>${SELECTED.map((s, idx) => { const txt = fn(s), v = numFn ? vals[idx] : 0, win = best > 0 && v === best, kind = isGpuRow ? "gpu" : "cpu", pct = bar === "sc" ? scorePct(v, kind) : Math.round(v / maxV * 100), bCol = bar === "sc" && isTopTier(v, kind) ? "background:#F59E0B" : ""; return `<td class="${win ? "win-val" : ""}">${txt}${bar && v > 0 ? `<div class="prog-bg"><div class="prog-fill" style="width:${pct}%;${bCol}"></div></div>` : ""}</td>`; }).join("")}</tr>`;
  }).join("");
  const thCols = SELECTED.map((s, i) => `<th><div style="display:flex;align-items:flex-start;justify-content:space-between;gap:4px"><span>${s.name.replace(/\s+with\s+.*$/i, "")}</span><button type="button" class="th-del" onclick="SELECTED.splice(${i},1);applyFilter();renderCompare()">✕</button></div></th>`).join("");
  dock.innerHTML = `<div class="rz l" data-dir="l"></div><div class="rz r" data-dir="r"></div><div class="rz t" data-dir="t"></div><div class="rz b" data-dir="b"></div><div class="dock-header" title="按住即時拖曳移動視窗"><span style="font-size:.75rem;color:#94a3b8;font-weight:700">☰ 已選 ${SELECTED.length}/4 項對比</span><div style="display:flex;gap:5px;align-items:center"><button class="cmp-btn ${CMP_DIFF ? "active" : ""}" onclick="CMP_DIFF=!CMP_DIFF;renderCompare()">只看差異</button><button class="cmp-btn" onclick="SELECTED=[];applyFilter();renderCompare()">清空</button><button class="th-del" style="padding:3px 7px;font-size:.75rem" title="收起為右側浮動條" onclick="CMP_OPEN=false;renderCompare()">✕</button></div></div><div class="dial-group" style="margin-top:6px"><span class="dial-label">維度</span><div class="dial-wheel" id="cmpTabDial"></div></div><div class="cmp-scroll"><table id="cmpTable"><thead><tr><th>項目</th>${thCols}</tr></thead><tbody>${body || `<tr><td colspan="5">所有項目規格完全相同</td></tr>`}</tbody></table></div>`;
  const tabs = [{ val: "all", label: "全部規格" }, { val: "score", label: "核心跑分" }, { val: "arch", label: "運算架構" }, { val: "mem", label: "記憶體介面" }, { val: "power", label: "功耗與繪圖" }];
  cmpDial = new DialWheel(document.getElementById("cmpTabDial"), tabs, { compactStep: true, idx: Math.max(0, tabs.findIndex(t => t.val === CMP_CAT)), onChange: it => { CMP_CAT = it.val; renderCompare(); } });
  bindDockMoveResize(dock);
}
function syncSortBubble() {
  const b = document.getElementById("sortDirBtn");
  if (b) b.textContent = state.dir === 1 ? "升序 ↑" : "降序 ↓";
}
function resetAllFilters() {
  const inp = document.getElementById("searchInput"); if (inp) inp.value = "";
  state.q = ""; state.chips = []; renderSearchChips();
  [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource, state.empty].forEach(s => s.clear());
  filterDials.forEach(d => { d.idx = 0; d.setEmpty(false); d.render(); }); applyFilter();
}
syncSortBubble();
if (document.getElementById("sortDirBtn")) document.getElementById("sortDirBtn").onclick = () => {
  state.dir = state.dir === -1 ? 1 : -1; syncSortBubble(); applyFilter();
};
// ==================== [7/8] 比較艙渲染與排序按鈕綁定結束 ====================


// ==================== [8/8] 搜尋泡泡生成引擎、無限滾動與雙模式資料載入 ====================
function renderSearchChips() {
  const inp = document.getElementById("searchInput"), wrap = inp?.parentElement; if (!inp || !wrap) return;
  wrap.querySelectorAll(".q-chip").forEach(el => el.remove());
  state.chips.forEach((txt, i) => {
    const sp = document.createElement("span"); sp.className = "q-chip";
    sp.innerHTML = `<span>${txt}</span><button type="button" title="移除此條件">×</button>`;
    sp.querySelector("button").onclick = e => { e.stopPropagation(); state.chips.splice(i, 1); renderSearchChips(); applyFilter(); };
    wrap.insertBefore(sp, inp);
  });
  wrap.scrollTop = wrap.scrollHeight;
}
// ==================== [8/8] 搜尋泡泡生成引擎、無限滾動與雙模式資料載入 ====================

// 搜尋框事件綁定 - 修正版本
const searchEl = document.getElementById("searchInput");
if (searchEl) {
  const clrBtn = document.createElement("button"); clrBtn.type = "button"; clrBtn.id = "clearFilterBtn"; clrBtn.className = "cmp-btn";
  clrBtn.style.cssText = "display:none;white-space:nowrap;border-color:rgba(244,63,94,.45);background:rgba(244,63,94,.14);color:#FDA4AF;padding:6px 10px;border-radius:10px;font-weight:600";
  clrBtn.onclick = resetAllFilters; (searchEl.closest(".sb-search-wrap") || searchEl).insertAdjacentElement("afterend", clrBtn);
  
  // 保存原始 applyFilter 引用
  const originalApplyFilter = window.applyFilter || applyFilter;
  
  // 重新定義全域 applyFilter
  window.applyFilter = function() {
    originalApplyFilter();
    const cnt = state.chips.length + (state.q.trim() ? 1 : 0) + [state.type, state.brand, state.plat, state.src, state.ram, state.socket, state.igpu, state.isa, state.aiSource, state.empty].reduce((a, s) => a + s.size, 0);
    clrBtn.style.display = cnt > 0 ? "inline-flex" : "none";
    clrBtn.textContent = window.innerWidth <= 768 ? `✕ 清除 (${cnt})` : `✕ 清除篩選 (${cnt})`;
  };
  
  // 綁定輸入事件
  searchEl.oninput = e => {
    const val = e.target.value;
    if (/[,，、]/.test(val)) {
      const parts = val.split(/[,，、]/); const tail = parts.pop();
      parts.map(s => s.trim()).filter(Boolean).forEach(t => { if (!state.chips.includes(t)) state.chips.push(t); });
      searchEl.value = state.q = tail; renderSearchChips();
    } else state.q = val;
    window.applyFilter();
  };
  
  // 綁定鍵盤事件
  searchEl.onkeydown = e => {
    if (e.key === "Enter" && searchEl.value.trim()) { 
      e.preventDefault(); 
      const t = searchEl.value.trim(); 
      if (!state.chips.includes(t)) state.chips.push(t); 
      searchEl.value = state.q = ""; 
      renderSearchChips(); 
      window.applyFilter(); 
    }
    else if (e.key === "Backspace" && !searchEl.value && state.chips.length) { 
      state.chips.pop(); 
      renderSearchChips(); 
      window.applyFilter(); 
    }
  };
}
const moreEl = document.getElementById("moreBtn");
if (moreEl) { moreEl.onclick = () => { SHOWN += 36; renderCards(); }; new IntersectionObserver(e => { if (e[0].isIntersecting && SHOWN < FILTERED.length) { SHOWN += 36; renderCards(); } }, { rootMargin: "300px" }).observe(moreEl); }
function bootData(data) { ALL_DATA = data; updateScoreScale(data); applyFilter(); }
function bootFail(err) { const p = document.getElementById("statusPill"); if (p) p.textContent = "資料載入失敗: " + err.message; }
if (location.protocol === "file:") { const s = document.createElement("script"); s.src = "data.js?t=" + Date.now(); s.onload = () => { const data = window.__SILICONBENCH_DATA__ || window.SILICONBENCH_DATA; data ? bootData(data) : bootFail(new Error("data.js 未定義資料")); }; s.onerror = () => bootFail(new Error("找不到 data.js")); document.head.appendChild(s); }
else fetch("data.json?t=" + Date.now()).then(r => r.json()).then(bootData).catch(bootFail);
// ==================== [8/8] 全部初始化結束 ====================