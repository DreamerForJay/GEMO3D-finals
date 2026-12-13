// 滅點／地平線量測：離線頁面邏輯（無外部依賴）
'use strict';
const D = window.HVP_DATA;
const KEY = 'gemo3d_hvp_v1';
const COL = {L: '#1f6fd1', R: '#d23c3c', H: '#1e9e4a', GT: '#e08a1e', CY: '#b620e0'};
let S = load();           // {id: {lines, status}}
let cur = 0, imgs = {}, sel = null, drag = null;

function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
function save() { localStorage.setItem(KEY, JSON.stringify(S)); }
// 線來源：limes＝爬坡隊 LIMES 自車道線（近場直線段，預設）；hough＝舊版自動偵測（2026-12-06）
let SRC = localStorage.getItem(KEY + '_src') || 'limes';
const srcOf = e => (SRC === 'limes' && e.limes_lines) ? 'limes' : 'hough';
const autoOf = e => srcOf(e) === 'limes' ? e.limes_lines : e.auto_lines;
const sk = e => srcOf(e) === 'limes' ? e.id + '|limes' : e.id;   // 舊版調整紀錄沿用 e.id
const st = e => S[sk(e)] || {lines: JSON.parse(JSON.stringify(autoOf(e))), status: 'auto'};
const setSt = (e, v) => { S[sk(e)] = v; save(); };
const SRCNAME = {limes: '爬坡隊 LIMES', hough: '舊版 Hough'};
function setSrc(v) {
  SRC = v; localStorage.setItem(KEY + '_src', v); sel = null;
  document.querySelectorAll('.srcSel').forEach(x => x.value = v);
  renderList(); draw(); if (document.getElementById('tab-compare').classList.contains('on')) renderCompare();
}
window.setSrc = setSrc;

// ---------- 幾何 ----------
const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
function vp(lines) {
  const l1 = cross([...lines[0][0], 1], [...lines[0][1], 1]), l2 = cross([...lines[1][0], 1], [...lines[1][1], 1]);
  const v = cross(l1, l2);
  const n = Math.hypot(l1[0], l1[1]) * Math.hypot(l2[0], l2[1]);
  if (!n || Math.abs(v[2]) / n < 1e-6) return null;
  return [v[0] / v[2], v[1] / v[2]];
}
const deg = r => r * 180 / Math.PI;
function measure(e) {
  const s = st(e), v = vp(s.lines);
  if (!v) return {ok: false, s};
  const pitch = deg(Math.atan2(v[1] - e.cy, e.fy));
  return {ok: true, s, vx: v[0], y: v[1], pct: v[1] / e.H * 100, pitch,
          err: e.gt_pitch == null ? null : pitch - e.gt_pitch};
}
const fmt = (x, d = 2, sign = true) => x == null ? '—' : (sign && x >= 0 ? '+' : '') + x.toFixed(d);

// ---------- 分頁 ----------
function showTab(t) {
  document.querySelectorAll('nav.tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === t));
  document.querySelectorAll('.tab').forEach(s => s.classList.toggle('on', s.id === 'tab-' + t));
  if (t === 'measure') draw();
  if (t === 'compare') renderCompare();
}
window.showTab = showTab;
document.querySelectorAll('nav.tabs button').forEach(b => b.onclick = () => showTab(b.dataset.tab));

// ---------- 清單 ----------
const BADGE = {auto: ['b-auto', '自動'], adj: ['b-adj', '已調整'], ok: ['b-ok', '已確認'], ex: ['b-ex', '排除']};
function renderList() {
  const el = document.getElementById('list');
  el.innerHTML = '';
  ['CARLA', 'KITTI'].forEach(ds => {
    const h = document.createElement('h3');
    h.textContent = ds === 'CARLA' ? 'CARLA 模擬（已知角度）' : 'KITTI 真實（平直路段）';
    el.appendChild(h);
    D.forEach((e, i) => {
      if (e.dataset !== ds) return;
      const m = measure(e), b = BADGE[m.s.status];
      const d = document.createElement('div');
      d.className = 'item' + (i === cur ? ' on' : '');
      const label = ds === 'CARLA' ? `${e.name} <small class="v">真值 ${fmt(e.gt_pitch, 0)}°</small>` : e.name;
      const fb = SRC === 'limes' && srcOf(e) === 'hough' ? ' <small class="v" title="LIMES 沒抓到自車道左右一對線，改用舊版 Hough">（Hough）</small>' : '';
      const qw = SRC === 'limes' && srcOf(e) === 'limes' && e.dataset === 'KITTI' && e.limes_theta0_deg == null ? ' <small class="v" title="LIMES 近場品質檢查未通過，線段短或彎，角度僅供參考">⚠</small>' : '';
      d.innerHTML = `<span class="nm">${label}${fb}${qw}</span><span class="v">${m.ok ? fmt(m.pitch) + '°' : '—'}<span class="badge ${b[0]}">${b[1]}</span></span>`;
      d.onclick = () => { cur = i; sel = null; renderList(); draw(); };
      el.appendChild(d);
    });
  });
}

// ---------- 畫布 ----------
const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
const loupe = document.getElementById('loupe'), lctx = loupe.getContext('2d');
function getImg(e, cb) {
  if (imgs[e.id]) return cb(imgs[e.id]);
  const im = new Image(); im.onload = () => { imgs[e.id] = im; cb(im); }; im.src = e.img;
}
function drawScene(c, e, im, opt = {}) {
  const m = measure(e), s = m.s;
  c.drawImage(im, 0, 0);
  const W = e.W, lw = opt.lw || 2.5;
  c.lineWidth = 2.5; c.setLineDash([10, 6]); c.strokeStyle = COL.CY;
  c.beginPath(); c.moveTo(0, e.cy); c.lineTo(W, e.cy); c.stroke();
  if (e.gt_pitch != null) {
    const gy = e.cy + e.fy * Math.tan(e.gt_pitch * Math.PI / 180);
    c.strokeStyle = COL.GT; c.setLineDash([3, 4]); c.lineWidth = 2;
    c.beginPath(); c.moveTo(0, gy); c.lineTo(W, gy); c.stroke();
  }
  c.setLineDash([]);
  if (m.ok) {
    c.strokeStyle = COL.H; c.lineWidth = lw;
    c.beginPath(); c.moveTo(0, m.y); c.lineTo(W, m.y); c.stroke();
  }
  s.lines.forEach((l, k) => {
    const col = k ? COL.R : COL.L;
    c.strokeStyle = col; c.lineWidth = lw;
    c.beginPath(); c.moveTo(...l[0]); c.lineTo(...l[1]); c.stroke();
    if (m.ok) {  // 延伸到滅點
      const far = Math.abs(l[0][1] - m.y) > Math.abs(l[1][1] - m.y) ? l[0] : l[1];
      c.setLineDash([7, 5]); c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(...far); c.lineTo(m.vx, m.y); c.stroke(); c.setLineDash([]);
    }
    if (!opt.noHandles) l.forEach((p, j) => {
      const on = sel && sel[0] === k && sel[1] === j;
      c.beginPath(); c.arc(p[0], p[1], on ? 9 : 7, 0, 7);
      c.fillStyle = col; c.fill(); c.lineWidth = on ? 3 : 2; c.strokeStyle = '#fff'; c.stroke();
    });
  });
  if (m.ok) star(c, m.vx, m.y, 13);
  return m;
}
function star(c, x, y, r) {
  c.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r;
    c.lineTo(x + rr * Math.cos(a), y + rr * Math.sin(a));
  }
  c.closePath(); c.fillStyle = '#ffd400'; c.fill(); c.lineWidth = 1.5; c.strokeStyle = '#000'; c.stroke();
}
function draw() {
  const e = D[cur];
  getImg(e, im => {
    if (cv.width !== e.W) { cv.width = e.W; cv.height = e.H; }
    const m = drawScene(ctx, e, im);
    document.getElementById('imgTitle').textContent =
      e.dataset === 'CARLA' ? `CARLA ${e.name}（設定角度 ${fmt(e.gt_pitch, 0)}°）` : `KITTI ${e.name}`;
    document.getElementById('imgSrc').textContent = e.src.replace('/home/e114/KITTI_ROOT/', 'KITTI_ROOT/');
    document.getElementById('lgGt').style.display = e.gt_pitch == null ? 'none' : '';
    document.getElementById('rPitch').textContent = m.ok ? fmt(m.pitch) + '°' : '兩線平行';
    document.getElementById('rY').textContent = m.ok ? m.y.toFixed(1) + ' px' : '—';
    document.getElementById('rPct').textContent = m.ok ? m.pct.toFixed(2) + ' %（H = ' + e.H + '）' : '—';
    document.getElementById('rK').textContent = `${e.cy.toFixed(1)}／${e.fy.toFixed(1)}`;
    document.getElementById('rSrc').textContent = SRCNAME[srcOf(e)] + (SRC === 'limes' && srcOf(e) === 'hough' ? '（LIMES 沒抓到線對）' : '');
    document.getElementById('rTh').textContent = e.limes_theta0_deg == null ? '未通過品質檢查' : `${fmt(-e.limes_theta0_deg)}°（θ0 = ${fmt(e.limes_theta0_deg)}°，正＝低頭）`;
    document.getElementById('rGtL').style.display = document.getElementById('rGt').style.display = e.gt_pitch == null ? 'none' : '';
    document.getElementById('rGt').textContent = e.gt_pitch == null ? '' : `${fmt(e.gt_pitch, 1)}°（誤差 ${fmt(m.err)}°）`;
    document.getElementById('rSens').textContent =
      `精度參考：地平線每偏 1 px ≈ ${deg(Math.atan(1 / e.fy)).toFixed(3)}°。` +
      (e.dataset === 'KITTI' ? ' 單張會受車身晃動與坡度影響，請看「③ 比較結果」的多張平均。' : '');
    renderCoords();
  });
}
function renderCoords() {
  const e = D[cur], s = st(e), el = document.getElementById('coords');
  const names = [['左線 近', 0, 1], ['左線 遠', 0, 0], ['右線 近', 1, 1], ['右線 遠', 1, 0]];
  el.innerHTML = '<span></span><span class="muted">x</span><span class="muted">y</span>';
  names.forEach(([n, k, j]) => {
    // 「近」= y 較大的點
    const jj = s.lines[k][0][1] > s.lines[k][1][1] ? (j ? 0 : 1) : j;
    const lab = document.createElement('span'); lab.textContent = n; lab.style.color = k ? COL.R : COL.L; el.appendChild(lab);
    [0, 1].forEach(ax => {
      const inp = document.createElement('input'); inp.type = 'number'; inp.step = '0.5';
      inp.value = s.lines[k][jj][ax].toFixed(1);
      inp.onchange = () => { const t = st(e); t.lines[k][jj][ax] = parseFloat(inp.value) || 0; t.status = 'adj'; setSt(e, t); draw(); renderList(); };
      el.appendChild(inp);
    });
  });
}

// ---------- 拖曳／放大鏡／鍵盤 ----------
function toImg(ev) {
  const r = cv.getBoundingClientRect();
  return [(ev.clientX - r.left) * cv.width / r.width, (ev.clientY - r.top) * cv.height / r.height];
}
function hit(p) {
  const s = st(D[cur]), r = 14 * cv.width / cv.getBoundingClientRect().width;
  for (let k = 0; k < 2; k++) for (let j = 0; j < 2; j++)
    if (Math.hypot(s.lines[k][j][0] - p[0], s.lines[k][j][1] - p[1]) < r) return [k, j];
  return null;
}
cv.addEventListener('pointerdown', ev => {
  const h = hit(toImg(ev)); sel = h; drag = h;
  if (h) cv.setPointerCapture(ev.pointerId);
  draw();
});
cv.addEventListener('pointermove', ev => {
  const p = toImg(ev);
  cv.style.cursor = drag ? 'grabbing' : hit(p) ? 'grab' : 'crosshair';
  if (!drag) return;
  const e = D[cur], t = st(e);
  t.lines[drag[0]][drag[1]] = [Math.max(0, Math.min(e.W, p[0])), Math.max(0, Math.min(e.H, p[1]))];
  t.status = 'adj'; setSt(e, t);
  draw(); getImg(e, im => showLoupe(ev, p, im));
  renderList();
});
const endDrag = () => { if (drag) { drag = null; loupe.style.display = 'none'; draw(); } };
cv.addEventListener('pointerup', endDrag); cv.addEventListener('pointercancel', endDrag);
function showLoupe(ev, p, im) {
  const r = cv.getBoundingClientRect(), Z = 5, sz = 170, half = sz / Z / 2;
  lctx.imageSmoothingEnabled = false;
  lctx.clearRect(0, 0, sz, sz);
  lctx.save(); lctx.beginPath(); lctx.arc(sz / 2, sz / 2, sz / 2, 0, 7); lctx.clip();
  lctx.fillStyle = '#000'; lctx.fillRect(0, 0, sz, sz);
  lctx.drawImage(im, p[0] - half, p[1] - half, half * 2, half * 2, 0, 0, sz, sz);
  // 目前這條線（細線），方便對齊車道線邊緣
  const l = st(D[cur]).lines[drag[0]], T = q => [(q[0] - p[0]) * Z + sz / 2, (q[1] - p[1]) * Z + sz / 2];
  const a = T(l[0]), b = T(l[1]), dx = b[0] - a[0], dy = b[1] - a[1];
  lctx.strokeStyle = drag[0] ? COL.R : COL.L; lctx.lineWidth = 1.5;
  lctx.beginPath(); lctx.moveTo(a[0] - dx * 5, a[1] - dy * 5); lctx.lineTo(a[0] + dx * 5, a[1] + dy * 5); lctx.stroke();
  lctx.strokeStyle = 'rgba(255,255,255,.95)'; lctx.lineWidth = 1;
  lctx.beginPath(); lctx.moveTo(sz / 2, sz / 2 - 14); lctx.lineTo(sz / 2, sz / 2 + 14); lctx.moveTo(sz / 2 - 14, sz / 2); lctx.lineTo(sz / 2 + 14, sz / 2); lctx.stroke();
  lctx.restore();
  lctx.fillStyle = 'rgba(0,0,0,.6)'; lctx.fillRect(sz / 2 - 40, sz - 26, 80, 18);
  lctx.fillStyle = '#fff'; lctx.font = '12px sans-serif'; lctx.textAlign = 'center';
  lctx.fillText(`${p[0].toFixed(1)}, ${p[1].toFixed(1)}`, sz / 2, sz - 13);
  const x = ev.clientX - r.left, y = ev.clientY - r.top;
  loupe.style.left = (x > r.width - 200 ? x - 190 : x + 20) + 'px';
  loupe.style.top = Math.max(0, y - 190) + 'px';
  loupe.style.display = 'block';
}
document.addEventListener('keydown', ev => {
  if (!document.getElementById('tab-measure').classList.contains('on') || ev.target.tagName === 'INPUT') return;
  if (!sel) { if (ev.key === 'ArrowRight') nav(1); if (ev.key === 'ArrowLeft') nav(-1); return; }
  const d = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[ev.key];
  if (!d) { if (ev.key === 'Escape') { sel = null; draw(); } return; }
  ev.preventDefault();
  const e = D[cur], t = st(e), k = ev.shiftKey ? 5 : 0.5;
  t.lines[sel[0]][sel[1]][0] += d[0] * k; t.lines[sel[0]][sel[1]][1] += d[1] * k;
  t.status = 'adj'; setSt(e, t); draw(); renderList();
});
function nav(d) { cur = (cur + d + D.length) % D.length; sel = null; renderList(); draw(); }

// ---------- 按鈕 ----------
const $ = id => document.getElementById(id);
$('bPrev').onclick = () => nav(-1);
$('bNext').onclick = () => nav(1);
$('bOk').onclick = () => { const e = D[cur], t = st(e); t.status = 'ok'; setSt(e, t); nav(1); };
$('bEx').onclick = () => { const e = D[cur], t = st(e); t.status = t.status === 'ex' ? 'adj' : 'ex'; setSt(e, t); renderList(); draw(); };
$('bReset').onclick = () => { delete S[sk(D[cur])]; save(); sel = null; renderList(); draw(); };
$('bPng').onclick = () => {
  const e = D[cur];
  getImg(e, im => {
    const pad = 70, c = document.createElement('canvas'); c.width = e.W; c.height = e.H + pad;
    const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
    const m = drawScene(x, e, im, {noHandles: false});
    caption(x, e, m, e.H + 8);
    dl(c.toDataURL('image/png'), `horizon_${e.id}.png`);
  });
};
function caption(x, e, m, y0) {
  x.fillStyle = '#1d2430'; x.font = 'bold 22px "Noto Sans CJK TC",sans-serif';
  const t1 = `${e.dataset} ${e.name}　pitch ${m.ok ? fmt(m.pitch) : '—'}°　地平線 Y ${m.ok ? m.y.toFixed(1) : '—'} px（${m.ok ? m.pct.toFixed(2) : '—'} %）`;
  x.fillText(t1, 10, y0 + 24);
  x.font = '16px "Noto Sans CJK TC",sans-serif'; x.fillStyle = '#667085';
  x.fillText(`cy=${e.cy.toFixed(1)}  fy=${e.fy.toFixed(1)}` + (e.gt_pitch != null ? `　CARLA 真值 ${fmt(e.gt_pitch, 1)}°，誤差 ${fmt(m.err)}°` : '') + '　綠＝地平線　紫虛＝光心高度', 10, y0 + 50);
}
function dl(url, name) { const a = document.createElement('a'); a.href = url; a.download = name; a.click(); }

// ---------- 比較 ----------
function rows() { return D.map(e => ({e, m: measure(e)})); }
function stats(a) {
  const n = a.length; if (!n) return null;
  const mean = a.reduce((s, x) => s + x, 0) / n;
  const sd = n > 1 ? Math.sqrt(a.reduce((s, x) => s + (x - mean) ** 2, 0) / (n - 1)) : 0;
  return {n, mean, sd, min: Math.min(...a), max: Math.max(...a)};
}
function renderCompare() {
  const R = rows();
  const kit = R.filter(r => r.e.dataset === 'KITTI' && r.m.ok && r.m.s.status !== 'ex');
  const car = R.filter(r => r.e.dataset === 'CARLA' && r.m.ok && r.m.s.status !== 'ex');
  const ks = stats(kit.map(r => r.m.pitch)), c0 = car.find(r => r.e.gt_pitch === 0);
  const maxErr = car.length ? Math.max(...car.map(r => Math.abs(r.m.err))) : null;
  const nUnchecked = R.filter(r => r.m.s.status === 'auto').length;
  let h = `<div class="muted">目前車道線來源：<b>${SRCNAME[SRC]}</b>（LIMES 沒抓到線對的影像自動用 Hough，表格「線來源」欄可看）</div>`;
  if (maxErr != null) h += `<div>✅ <b>方法可信</b>：CARLA ${car.length} 個已知角度，估計值和真值的最大誤差為 <b>${maxErr.toFixed(2)}°</b>。</div>`;
  if (ks) h += `<div>📷 <b>KITTI 俯仰角</b>：${ks.n} 張平直路段，平均 <b>${fmt(ks.mean)}°</b>，標準差 ${ks.sd.toFixed(2)}°，範圍 ${fmt(ks.min)}～${fmt(ks.max)}°。</div>`;
  if (ks && c0) {
    const d = ks.mean - c0.m.pitch;
    h += `<div>⚖️ <b>與 CARLA 0° 相比</b>：差 <b>${fmt(d)}°</b>（約 ${(Math.abs(d) * Math.PI / 180 * c0.e.fy).toFixed(1)} px），` +
      (Math.abs(d) <= ks.sd ? '落在 KITTI 本身的張與張差異範圍內，<b>看不出兩者的安裝俯仰角有明顯不同</b>。' : '<b>超出</b> KITTI 本身的張與張差異範圍，兩者的安裝角可能不同。') + '</div>';
  }
  if (nUnchecked) h += `<div class="warn">還有 ${nUnchecked} 張是「自動」狀態，尚未經人工確認。建議到「② 檢查與微調」逐張看過，再引用這些數字。</div>`;
  $('summary').innerHTML = h;
  chartA($('chA').getContext('2d'), car);
  chartB($('chB').getContext('2d'), kit, ks, c0);
  let t = '<tr><th>影像</th><th>線來源</th><th>狀態</th><th>地平線 Y (px)</th><th>佔高度 %</th><th>cy</th><th>估計 pitch (°)</th><th>真值 (°)</th><th>誤差 (°)</th></tr>';
  R.forEach(({e, m}) => {
    t += `<tr><td>${e.dataset} ${e.name}</td><td>${SRCNAME[srcOf(e)]}</td><td>${BADGE[m.s.status][1]}</td><td>${m.ok ? m.y.toFixed(1) : '—'}</td><td>${m.ok ? m.pct.toFixed(2) : '—'}</td><td>${e.cy.toFixed(1)}</td><td>${m.ok ? fmt(m.pitch) : '—'}</td><td>${fmt(e.gt_pitch, 1)}</td><td>${fmt(m.err)}</td></tr>`;
  });
  $('tbl').innerHTML = t;
}
function axes(c, x0, y0, w, h, xr, yr, xl, yl, xt, yt) {
  const X = v => x0 + (v - xr[0]) / (xr[1] - xr[0]) * w, Y = v => y0 + h - (v - yr[0]) / (yr[1] - yr[0]) * h;
  c.strokeStyle = '#e3e7ee'; c.lineWidth = 1; c.fillStyle = '#667085'; c.font = '15px "Noto Sans CJK TC",sans-serif';
  xt.forEach(v => { c.beginPath(); c.moveTo(X(v), y0); c.lineTo(X(v), y0 + h); c.stroke(); c.textAlign = 'center'; c.fillText(v, X(v), y0 + h + 20); });
  (yt || []).forEach(v => { c.beginPath(); c.moveTo(x0, Y(v)); c.lineTo(x0 + w, Y(v)); c.stroke(); c.textAlign = 'right'; c.fillText(v, x0 - 8, Y(v) + 5); });
  c.fillStyle = '#1d2430'; c.textAlign = 'center'; c.fillText(xl, x0 + w / 2, y0 + h + 44);
  if (yl) { c.save(); c.translate(x0 - 50, y0 + h / 2); c.rotate(-Math.PI / 2); c.fillText(yl, 0, 0); c.restore(); }
  return [X, Y];
}
function chartA(c, car) {
  const W = c.canvas.width, H = c.canvas.height; c.clearRect(0, 0, W, H); c.fillStyle = '#fff'; c.fillRect(0, 0, W, H);
  const t = [-10, -5, 0, 5, 10];
  const [X, Y] = axes(c, 90, 20, W - 130, H - 90, [-12, 12], [-12, 12], 'CARLA 設定的真實俯仰角（°）', '用滅點估計的俯仰角（°）', t, t);
  c.strokeStyle = '#999'; c.setLineDash([6, 5]); c.beginPath(); c.moveTo(X(-12), Y(-12)); c.lineTo(X(12), Y(12)); c.stroke(); c.setLineDash([]);
  car.forEach(r => {
    c.beginPath(); c.arc(X(r.e.gt_pitch), Y(r.m.pitch), 8, 0, 7); c.fillStyle = '#e08a1e'; c.fill();
    c.fillStyle = '#1d2430'; c.textAlign = 'left'; c.font = '14px sans-serif';
    c.fillText(`${fmt(r.m.pitch)}°`, X(r.e.gt_pitch) + 12, Y(r.m.pitch) + 5);
  });
}
function chartB(c, kit, ks, c0) {
  const W = c.canvas.width, H = c.canvas.height; c.clearRect(0, 0, W, H); c.fillStyle = '#fff'; c.fillRect(0, 0, W, H);
  const vals = kit.map(r => r.m.pitch).concat(c0 ? [c0.m.pitch] : []);
  const lim = Math.max(1, Math.ceil(Math.max(...vals.map(Math.abs), 0) * 2 + 0.2) / 2);
  const ticks = []; for (let v = -lim; v <= lim + 1e-9; v += lim > 2 ? 1 : 0.5) ticks.push(+v.toFixed(1));
  const x0 = 120, y0 = 20, w = W - 160, h = H - 90;
  const [X] = axes(c, x0, y0, w, h, [-lim, lim], [0, 1], '俯仰角（°，往上抬為正）', null, ticks, null);
  if (ks) { c.fillStyle = 'rgba(120,130,150,.18)'; c.fillRect(X(ks.mean - ks.sd), y0, X(ks.mean + ks.sd) - X(ks.mean - ks.sd), h);
    c.strokeStyle = '#1f6fd1'; c.lineWidth = 2.5; c.beginPath(); c.moveTo(X(ks.mean), y0); c.lineTo(X(ks.mean), y0 + h); c.stroke(); }
  if (c0) { c.strokeStyle = '#e08a1e'; c.lineWidth = 3; c.setLineDash([8, 5]); c.beginPath(); c.moveTo(X(c0.m.pitch), y0); c.lineTo(X(c0.m.pitch), y0 + h); c.stroke(); c.setLineDash([]); }
  const step = h / (kit.length + 1);
  kit.forEach((r, i) => {
    const y = y0 + step * (i + 1);
    c.fillStyle = '#667085'; c.textAlign = 'right'; c.font = '13px sans-serif'; c.fillText(r.e.name, x0 - 8, y + 4);
    c.beginPath(); c.arc(X(r.m.pitch), y, 6, 0, 7); c.fillStyle = '#1f6fd1'; c.fill();
  });
  c.font = '14px "Noto Sans CJK TC",sans-serif'; c.textAlign = 'left';
  if (ks) { c.fillStyle = '#1f6fd1'; c.fillText(`KITTI 平均 ${fmt(ks.mean)}° ± ${ks.sd.toFixed(2)}°（n=${ks.n}）`, x0 + 6, y0 + 16); }
  if (c0) { c.fillStyle = '#c06f00'; c.fillText(`CARLA 0°：${fmt(c0.m.pitch)}°`, x0 + 6, y0 + 36); }
}
$('bCsv').onclick = () => {
  const head = 'dataset,image,source,status,horizon_y_px,relative_height_pct,cy,fy,pitch_up_est_deg,pitch_up_gt_deg,pitch_err_deg,left_p1,left_p2,right_p1,right_p2';
  const lines = rows().map(({e, m}) => [e.dataset, e.name, e.src, m.s.status, m.ok ? m.y.toFixed(3) : '', m.ok ? m.pct.toFixed(4) : '',
    e.cy, e.fy, m.ok ? m.pitch.toFixed(4) : '', e.gt_pitch ?? '', m.err == null ? '' : m.err.toFixed(4),
    ...m.s.lines.flat().map(p => `"${p[0].toFixed(1)} ${p[1].toFixed(1)}"`)].join(','));
  dl('data:text/csv;charset=utf-8,﻿' + encodeURIComponent([head, ...lines].join('\n')), 'horizon_measurements.csv');
};
$('bJson').onclick = () => {
  const out = {}; D.forEach(e => out[e.id] = st(e));
  dl('data:application/json,' + encodeURIComponent(JSON.stringify(out, null, 1)), 'horizon_annotations.json');
};
$('fJson').onchange = ev => {
  const f = ev.target.files[0]; if (!f) return;
  f.text().then(t => { S = JSON.parse(t); save(); renderList(); renderCompare(); });
};
$('bClear').onclick = () => { if (confirm('清除所有手動調整，回到自動偵測？')) { S = {}; save(); renderList(); renderCompare(); } };
$('bChart').onclick = () => {
  renderCompare();
  const a = $('chA'), b = $('chB'), c = document.createElement('canvas');
  c.width = a.width + b.width + 40; c.height = a.height + 60;
  const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
  x.fillStyle = '#1d2430'; x.font = 'bold 22px "Noto Sans CJK TC",sans-serif';
  x.fillText('A. 方法驗證：CARLA 估計 vs 真值', 10, 30); x.fillText('B. KITTI 各張 vs CARLA 0°', a.width + 50, 30);
  x.drawImage(a, 0, 50); x.drawImage(b, a.width + 40, 50);
  dl(c.toDataURL('image/png'), 'horizon_compare_charts.png');
};

document.querySelectorAll('.srcSel').forEach(x => x.value = SRC);
renderList(); draw();
