// 1206 進度報告：依郭老師建議比較「學姊 CARLA 影像」與「KITTI 平坦路面」的地平線高度
// 用法：NODE_PATH=<含 pptxgenjs 的 node_modules> node build_report.cjs
// 數字來源（自動偵測，KITTI 尚未逐張人工確認）：
//   ../horizon_vp_tool/auto_measurements.csv（KITTI 13 張、CARLA 已知角度 5 張）
//   ./senior_carla_horizon.csv（學姊 CARLA 四組 776 張）
// 圖由 make_horizon_report_figures.py 產生
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const DIR = __dirname;
const ROOT = path.resolve(DIR, '../..');
const FONT = '微軟正黑體';
const INK = '1A1A1A', HEAD = '2E5E7E', ROW1 = 'D6DEE6', ROW2 = 'EBEFF3', MUTE = '595959', BOX = 'F2F4F7';
const W = 13.333, M = 0.6, CW = W - 2 * M;
const TOP = 1.35;

// ---------- 數據 ----------
function readCsv(p) {
  const [h, ...ls] = fs.readFileSync(p, 'utf8').trim().split('\n');
  const head = h.split(',');
  return ls.map(l => { const v = l.split(','); const o = {}; head.forEach((k, i) => o[k] = v[i]); return o; });
}
const auto = readCsv(path.join(ROOT, 'results/horizon_vp_tool/auto_measurements.csv'));
const senior = readCsv(path.join(DIR, 'senior_carla_horizon.csv'));
const num = (r, k) => Number(r[k]);
const kitti = auto.filter(r => r.dataset === 'KITTI');
const carlaVal = auto.filter(r => r.dataset === 'CARLA').sort((a, b) => num(a, 'pitch_up_gt_deg') - num(b, 'pitch_up_gt_deg'));
const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
const sd = a => { const m = mean(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
const sg = (x, d = 2) => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(d);
const CY = num(kitti[0], 'cy'), FY = num(kitti[0], 'fy');
const grp = rows => ({n: rows.length, v: mean(rows.map(r => num(r, 'horizon_y_px'))), vsd: sd(rows.map(r => num(r, 'horizon_y_px'))),
  t: mean(rows.map(r => num(r, 'pitch_up_est_deg'))), tsd: sd(rows.map(r => num(r, 'pitch_up_est_deg')))});
const GROUPS = [['sed', 'Sedan（Charger）'], ['sed_lincoln', 'Sedan（Lincoln）'], ['suv', 'SUV（Audi e-tron）'], ['com', 'Mini Cooper']];
const SG = Object.fromEntries(GROUPS.map(([k]) => [k, grp(senior.filter(r => r.set === k))]));
const SA = grp(senior), KA = grp(kitti);
const DIFF = KA.t - SA.t, DIFFPX = KA.v - SA.v;
const maxValErr = Math.max(...carlaVal.map(r => Math.abs(num(r, 'pitch_up_est_deg') - num(r, 'pitch_up_gt_deg'))));
const zerr = (d, z) => 1.65 / Math.tan(Math.atan(1.65 / z) + d * Math.PI / 180) - z;

// ---------- 版面工具 ----------
const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.title = '1206 進度報告';
const SCRIPT = [];
function pngSize(f) { const b = fs.readFileSync(path.join(DIR, f)); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function slide(title, notes) {
  const s = pres.addSlide();
  s.background = {color: 'FFFFFF'};
  if (title) s.addText(title, {x: M, y: 0.4, w: CW, h: 0.75, fontFace: FONT, fontSize: 28, bold: true, color: INK, align: 'left', valign: 'middle', margin: 0, isTextBox: true});
  s.addNotes(notes); SCRIPT.push([title || '封面', notes]);
  return s;
}
function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, Object.assign({x, y, w, h, fontFace: FONT, fontSize: 16, color: INK, valign: 'top', margin: 0, isTextBox: true}, o));
}
function bullets(s, items, x, y, w, h, o = {}) {
  text(s, items.map((t, i) => ({text: t, options: {bullet: {indent: 18}, breakLine: i < items.length - 1}})), x, y, w, h,
    Object.assign({fontSize: 22, paraSpaceAfter: 20}, o));
}
function img(s, f, x, y, w, h, align = 'c') {
  const [pw, ph] = pngSize(f); const r = Math.min(w / pw, h / ph); const iw = pw * r, ih = ph * r;
  const ix = align === 'c' ? x + (w - iw) / 2 : x;
  s.addImage({path: path.join(DIR, f), x: ix, y, w: iw, h: ih});
  return {x: ix, y, w: iw, h: ih};
}
function table(s, data, o) {
  const bold = o.boldRows || [], left = o.leftCols || [];
  delete o.boldRows; delete o.leftCols;
  const body = data.map((r, i) => r.map((c, j) => ({text: String(c), options: {
    fill: {color: i === 0 ? HEAD : (i % 2 ? ROW1 : ROW2)}, color: i === 0 ? 'FFFFFF' : INK,
    bold: i === 0 || bold.includes(i), align: left.includes(j) && i > 0 ? 'left' : 'center', valign: 'middle', fontFace: FONT,
  }})));
  s.addTable(body, Object.assign({border: {type: 'solid', pt: 0.75, color: 'FFFFFF'}, fontSize: 14, margin: 0.05}, o));
}
function box(s, t, x, y, w, h, o = {}) {
  text(s, t, x, y, w, h, Object.assign({fill: {color: BOX}, margin: 0.15, fontSize: 15}, o));
}

// 1 封面
let s = slide(null,
  '各位老師好。這週我照郭老師上次的建議，做了最快的那個驗證：比較學姊 CARLA 影像和 KITTI 平坦路面影像的地平線高度，' +
  '看看兩邊相機一開始的俯仰角到底有沒有不一樣。我會先說判讀標準和量法，再看結果，最後說接下來的方向。');
text(s, '1206 進度報告', M, 2.4, CW, 1.1, {fontSize: 44, bold: true, align: 'center', valign: 'middle'});
text(s, 'CARLA 與 KITTI 相機俯仰角比較：地平線高度驗證', M, 3.6, CW, 0.7, {fontSize: 24, color: MUTE, align: 'center', valign: 'middle'});

// 2 本週進度
s = slide('本週進度',
  '這週做了五件事。主要的是前三點：照郭老師的建議，把學姊 CARLA 訓練資料的地平線，跟 KITTI 平坦直路的地平線拿來比。' +
  `學姊的四組資料一共 ${SA.n} 張，KITTI 挑了 ${KA.n} 張平坦、筆直的道路。` +
  '另外，因為 KITTI 沒有角度的標準答案，我先用 CARLA 已知角度的影像確認這個量法是準的。最後把角度差換算成距離誤差，看影響多大。');
bullets(s, [
  '依郭老師建議：比較「學姊 CARLA 影像」與「KITTI 平坦路面」的地平線高度',
  `量測學姊 CARLA 四組訓練資料，共 ${SA.n} 張（Sedan ×2、SUV、Mini Cooper）`,
  `量測 KITTI ${KA.n} 張平坦直路影像`,
  '用 CARLA 已知俯仰角（−10°～+10°）確認量法準確',
  '把角度差換算成距離估算誤差',
], M + 0.3, TOP + 0.3, CW - 0.6, 4.8);

// 3 判讀標準
s = slide('郭老師的建議：先比較地平線高度',
  '郭老師用抬頭、低頭拍照來比喻。鏡頭往下低頭，畫面裡的地平線會往上走；鏡頭往上抬頭，地平線會往下走。上面三張是示意圖。' +
  '所以只要比較兩個資料集的地平線高度，就知道兩邊相機的俯仰角有沒有差。' +
  '判讀標準有兩種：如果地平線差很多，代表俯仰角真的不一樣，後面做角度校正就有根據；如果差不多，就代表問題不在俯仰角，應該轉去找其他誤差原因。');
img(s, 'fig_concept.png', M, TOP, CW, 2.55);
const bw = (CW - 0.4) / 2;
box(s, [{text: '情況一：地平線高度差很多', options: {bold: true, breakLine: true}},
  {text: '→ 兩邊相機俯仰角確實不同', options: {breakLine: true}},
  {text: '→ 可解釋 KITTI 誤差大，角度校正有理論根據', options: {}}], M, 4.35, bw, 1.35, {fontSize: 17});
box(s, [{text: '情況二：地平線高度差不多', options: {bold: true, breakLine: true}},
  {text: '→ 問題不在相機俯仰角', options: {breakLine: true}},
  {text: '→ 不再花時間在角度，轉查其他誤差原因', options: {}}], M + bw + 0.4, 4.35, bw, 1.35, {fontSize: 17});
text(s, 'GEMO3D 假設相機與路面平行；學姊的 CARLA 訓練資料相機為 0°，KITTI 相機角度未知。', M, 6.05, CW, 0.5, {fontSize: 15, color: MUTE});

// 4 名詞與量法
s = slide('量法與名詞：地平線高度是「位置」，不是距離',
  '這是實際量法。平坦筆直的路上，左右兩條道路邊線在現實中是平行的，拍成照片後延長會交在一點，這叫滅點。滅點在第幾列像素，就是地平線高度 v。' +
  '要特別說明，地平線高度是「在影像中的位置」，單位是像素，從影像最上面往下數，不是距離。' +
  '紫色虛線是光心高度 cy，代表相機完全水平時地平線應該在的位置，是 calib 檔給的。v 和 cy 差多少，就可以用公式換算成俯仰角。' +
  '這個方法只用影像幾何，沒有用到 GEMO3D。目前線是程式自動偵測的。');
const f4 = img(s, 'fig_method.png', M, TOP, CW, 3.0);
table(s, [['名詞', '意思'],
  ['地平線高度 v（px）', '滅點在影像的第幾列像素，從影像最上面往下數；是位置，不是距離'],
  ['光心高度 cy（px）', `相機水平時地平線應在的位置，calib 給定 ${CY.toFixed(1)} px`],
  ['影像高度 H、v/H', 'H = 375 px；v/H 是地平線在畫面中的相對高度（%）'],
  ['俯仰角 θ（°）', `θ = arctan((v − cy) / fy)，fy = ${FY.toFixed(1)} px；正＝抬頭，負＝低頭`]],
  {x: M, y: f4.y + f4.h + 0.25, w: CW, colW: [2.6, CW - 2.6], fontSize: 14, rowH: 0.36, leftCols: [1]});

// 5 比較對象
s = slide('比較對象：KITTI 的角度是「要量的未知數」',
  '先說清楚這次比的是什麼。學姊的 CARLA 訓練資料，相機都設成 0 度，我從 meta 檔確認過，外參裡沒有俯仰旋轉。' +
  'KITTI 沒有標示相機角度，所以 KITTI 的角度就是我們要量的東西，不是拿 KITTI 的某個角度去對 CARLA 同角度。' +
  '做法是把 KITTI 量出來的角度，跟學姊訓練用的 0 度比，看是不是一樣。' +
  '另外那組正負十度的 CARLA 影像，只是用來檢查量法準不準，因為它的角度是我們自己設定的，等於有標準答案。');
table(s, [['資料', '相機俯仰角', '張數', '這次的用途'],
  ['學姊 CARLA 訓練資料\nSedan ×2、SUV、Mini Cooper', '0°（meta 確認）', String(SA.n), '比較對象：GEMO3D 訓練時的相機'],
  ['KITTI 平坦直路', '未知（要量的）', String(KA.n), '比較對象：GEMO3D 測試時的相機'],
  ['CARLA 俯仰角實驗（11/29 生成）', '−10°、−5°、0°、+5°、+10°', String(carlaVal.length), '只用來檢查量法準不準']],
  {x: M, y: TOP + 0.1, w: CW, colW: [3.6, 2.9, 1.1, CW - 7.6], fontSize: 16, rowH: [0.5, 0.85, 0.6, 0.6], leftCols: [0, 3]});
box(s, [{text: '比較方式', options: {bold: true, breakLine: true}},
  {text: '量出 KITTI 的俯仰角 → 和學姊 CARLA 的 0° 比較 → 依郭老師的標準判斷差多少', options: {}}],
  M, 4.6, CW, 0.95, {fontSize: 17});

// 6 量法驗證
s = slide('先確認量法準確：CARLA 已知角度',
  'KITTI 沒有角度真值，所以先確認這把「尺」準不準。左圖橫軸是 CARLA 設定的角度，縱軸是用地平線量到的角度，點越貼近虛線越準。' +
  `五個角度的最大誤差是 ${maxValErr.toFixed(2)} 度，大約一點四個像素。` +
  `另外，學姊的 ${SA.n} 張訓練影像，meta 記錄都是 0 度，我們量到平均是 ${sg(SA.t)} 度，也非常接近。` +
  '所以這個方法量俯仰角的誤差大約在零點一度以內。這裡的真值是角度，不是距離。');
const f6 = img(s, 'fig_validation.png', M, TOP, 6.0, 5.4, 'l');
const vt = [['CARLA 設定', '量到', '誤差']];
carlaVal.forEach(r => vt.push([sg(num(r, 'pitch_up_gt_deg'), 0) + '°', sg(num(r, 'pitch_up_est_deg')) + '°', sg(num(r, 'pitch_up_est_deg') - num(r, 'pitch_up_gt_deg')) + '°']));
vt.push(['學姊資料 0°', sg(SA.t) + '°', sg(SA.t) + '°']);
const tx6 = f6.x + f6.w + 0.5;
table(s, vt, {x: tx6, y: TOP + 0.2, w: W - M - tx6, fontSize: 16, rowH: 0.45, boldRows: [vt.length - 1]});
text(s, `最大誤差 ${maxValErr.toFixed(2)}°（約 1.4 px）\n最後一列為學姊 ${SA.n} 張的平均`, tx6, TOP + 0.4 + 0.45 * vt.length, W - M - tx6, 0.9, {fontSize: 15, color: MUTE});

// 7 影像對照
s = slide('結果一：學姊 CARLA 與 KITTI 的地平線位置',
  '上面是學姊的 CARLA 訓練影像，下面是 KITTI 的一張平坦直路。綠線是量到的地平線，紫色虛線是光心高度。' +
  '兩張的綠線都幾乎和紫線重疊，也就是兩邊的地平線都在光心附近，相機都接近水平。' +
  '這只是兩張的例子，下一頁會看全部的統計。');
const f7 = img(s, 'fig_senior_vs_kitti.png', M, TOP - 0.05, 8.6, 5.9, 'l');
const s0 = senior.find(r => r.set === 'sed' && r.image === '000000'), k0 = kitti.find(r => r.image === '005727');
const tx7 = f7.x + f7.w + 0.4;
text(s, [
  {text: '學姊 CARLA', options: {bold: true, breakLine: true}},
  {text: `地平線 ${num(s0, 'horizon_y_px').toFixed(1)} px`, options: {breakLine: true}},
  {text: `俯仰角 ${sg(num(s0, 'pitch_up_est_deg'))}°`, options: {breakLine: true}},
  {text: ' ', options: {breakLine: true}},
  {text: 'KITTI 005727', options: {bold: true, breakLine: true}},
  {text: `地平線 ${num(k0, 'horizon_y_px').toFixed(1)} px`, options: {breakLine: true}},
  {text: `俯仰角 ${sg(num(k0, 'pitch_up_est_deg'))}°`, options: {breakLine: true}},
  {text: ' ', options: {breakLine: true}},
  {text: `光心高度 cy ${CY.toFixed(1)} px`, options: {breakLine: true}},
  {text: '兩張的綠線都貼近紫線', options: {}},
], tx7, TOP + 0.4, W - M - tx7, 4.6, {fontSize: 17});

// 8 地平線高度比較
s = slide('結果二：地平線高度幾乎相同',
  '這張是全部的統計。橫軸是資料組，左邊四組是學姊的 CARLA，最右邊是 KITTI；縱軸是地平線高度，單位像素，越上面代表影像越上方。右邊的軸是換算的俯仰角。' +
  '淡色小點是每一張影像，大點是平均，直線是正負一個標準差，紫色虛線是光心高度。' +
  `學姊四組的平均都在 172 到 173 像素之間，KITTI 平均 ${KA.v.toFixed(1)} 像素，兩邊只差 ${Math.abs(DIFFPX).toFixed(1)} 個像素，換成角度是 ${sg(DIFF)} 度，幾乎沒有差別。` +
  `比較不一樣的是 KITTI 張與張之間比較分散，標準差 ${KA.tsd.toFixed(2)} 度，學姊的只有 ${SA.tsd.toFixed(2)} 度。這代表真實道路上有車身晃動或路面起伏，這點下一步會用到。`);
const f8 = img(s, 'fig_horizon_compare.png', M, TOP, 7.3, 5.6, 'l');
const tx8 = f8.x + f8.w + 0.35;
const ct = [['資料', '地平線 v（px）', '俯仰角']];
GROUPS.forEach(([k, n]) => ct.push([n, `${SG[k].v.toFixed(1)} ± ${SG[k].vsd.toFixed(1)}`, sg(SG[k].t) + '°']));
ct.push([`學姊全部（${SA.n} 張）`, `${SA.v.toFixed(1)} ± ${SA.vsd.toFixed(1)}`, sg(SA.t) + '°']);
ct.push([`KITTI（${KA.n} 張）`, `${KA.v.toFixed(1)} ± ${KA.vsd.toFixed(1)}`, sg(KA.t) + '°']);
ct.push(['KITTI − 學姊', `${sg(DIFFPX, 1)} px`, sg(DIFF) + '°']);
table(s, ct, {x: tx8, y: TOP + 0.15, w: W - M - tx8, colW: [2.05, 1.45, W - M - tx8 - 3.5], fontSize: 13, rowH: 0.45, boldRows: [5, 6, 7], leftCols: [0]});
text(s, '數值為平均 ± 標準差', tx8, TOP + 0.35 + 0.45 * ct.length, W - M - tx8, 0.4, {fontSize: 12, color: MUTE});
box(s, [{text: '怎麼讀這張圖', options: {bold: true, breakLine: true}},
  {text: '縱軸是地平線在影像中的位置（px），不是距離', options: {bullet: true, breakLine: true}},
  {text: '點落在紫色虛線（cy）上 → 相機水平', options: {bullet: true, breakLine: true}},
  {text: '五組平均都貼著紫線，KITTI 只是比較分散', options: {bullet: true}}],
  M, TOP + 4.75, 7.3, 1.25, {fontSize: 14, paraSpaceAfter: 2});

// 9 KITTI 每張角度
s = slide(`結果三：KITTI ${KA.n} 張各自量到的角度`,
  'KITTI 本身沒有標示角度，每張圖上面寫的角度，就是用地平線量出來的結果。' +
  '大部分落在正負零點三度以內。紅字這幾張低頭超過零點三度，像 002907、005210，可能是那段路面稍微有起伏或車子在煞車，還要逐張人工確認。' +
  '這也說明真實道路上俯仰角會在零點幾度之間變動，是動態的，不是固定的安裝角。');
img(s, 'fig_kitti_gallery.png', M, TOP, CW, 4.3);
text(s, `每張標題為量到的俯仰角（正＝抬頭，負＝低頭）。紅字：|θ| > 0.3°。平均 ${sg(KA.t)}°，標準差 ${KA.tsd.toFixed(2)}°。`, M, 5.75, CW, 0.5, {fontSize: 15, color: MUTE});

// 10 逐張數據表
s = slide('逐張數據：KITTI 與學姊 CARLA 平均的差',
  '這頁是 KITTI 每一張的完整數據，給老師之後查。第一欄是 KITTI 的影像編號；第二欄是地平線在影像中的位置，單位像素；第三欄是它佔影像高度的百分比；' +
  '第四欄是換算出來的俯仰角；最後一欄是減掉學姊 CARLA 平均之後的差。最上面一列是學姊 CARLA 的平均，當作比較基準。' +
  '右邊的框是怎麼看這張表。目前數字是自動偵測的，人工確認完可能會有小幅變動。');
const dt = [['影像', '地平線 v (px)', 'v / H (%)', '俯仰角 θ (°)', '與學姊 CARLA 差 (°)']];
dt.push([`學姊 CARLA 平均（${SA.n} 張）`, SA.v.toFixed(1), (SA.v / 375 * 100).toFixed(2), sg(SA.t), '基準']);
kitti.forEach(r => dt.push([`KITTI ${r.image}`, num(r, 'horizon_y_px').toFixed(1), num(r, 'relative_height_pct').toFixed(2), sg(num(r, 'pitch_up_est_deg')), sg(num(r, 'pitch_up_est_deg') - SA.t)]));
dt.push(['KITTI 平均', KA.v.toFixed(1), (KA.v / 375 * 100).toFixed(2), sg(KA.t), sg(DIFF)]);
dt.push(['KITTI 標準差', KA.vsd.toFixed(1), (KA.vsd / 375 * 100).toFixed(2), KA.tsd.toFixed(2), '']);
table(s, dt, {x: M, y: TOP - 0.05, w: 7.9, colW: [2.5, 1.4, 1.2, 1.3, 1.5], fontSize: 11, rowH: 0.3, boldRows: [1, dt.length - 2, dt.length - 1], leftCols: [0]});
box(s, [{text: '怎麼看這張表', options: {bold: true, breakLine: true}},
  {text: '地平線 v：在影像中的第幾列像素（由上往下數），是位置不是距離', options: {bullet: true, breakLine: true}},
  {text: `v 比 cy（${CY.toFixed(1)}）大 → 地平線偏下 → 相機抬頭（θ 為正）`, options: {bullet: true, breakLine: true}},
  {text: '最後一欄接近 0 → 和學姊 CARLA 的相機角度一樣', options: {bullet: true, breakLine: true}},
  {text: `KITTI 平均只差 ${sg(DIFF)}°，約 ${Math.abs(DIFFPX).toFixed(1)} px`, options: {bullet: true}}],
  M + 8.3, TOP + 0.1, CW - 8.3, 4.4, {fontSize: 15, paraSpaceAfter: 8});
text(s, '數值為自動偵測，人工逐張確認中。', M + 8.3, TOP + 4.7, CW - 8.3, 0.4, {fontSize: 13, color: MUTE});

// 11 距離誤差
s = slide('角度差會造成多少距離誤差',
  '接著把角度差換算成距離誤差。假設相機高 1.65 公尺，模型以為相機是水平的，但實際差了幾度，算出來的距離會差多少。橫軸是實際距離，縱軸是估算誤差，正的是估太遠。' +
  `黑線是我們實測的平均差 ${sg(DIFF)} 度，幾乎貼著零，到六十公尺也不到一公尺。紅線是差一度的情況，四十公尺就會差十幾公尺。` +
  'GEMO3D 之前在 KITTI 五到四十公尺的平均誤差是十二點八八公尺，所以 KITTI 的誤差不是初始俯仰角造成的。' +
  '但藍線是 KITTI 張與張之間零點二八度的變化，在四十公尺會差四到五公尺，這是動態俯仰的影響。');
const f11 = img(s, 'fig_distance_error.png', M, TOP, 7.4, 5.4, 'l');
const tx11 = f11.x + f11.w + 0.4;
table(s, [['角度差', '20 m', '40 m', '60 m'],
  [`${sg(DIFF)}°（實測）`, ...[20, 40, 60].map(z => sg(zerr(DIFF, z), 1))],
  ['±0.28°（張間）', ...[20, 40, 60].map(z => `${sg(zerr(0.28, z), 1)}\n${sg(zerr(-0.28, z), 1)}`)],
  ['±1°（對照）', ...[20, 40, 60].map(z => `${sg(zerr(1, z), 1)}\n${sg(zerr(-1, z), 1)}`)]],
  {x: tx11, y: TOP + 0.15, w: W - M - tx11, colW: [1.55, 1.05, 1.05, W - M - tx11 - 3.65], fontSize: 11, rowH: [0.4, 0.4, 0.55, 0.55]});
text(s, '單位：公尺；正＝估太遠\n相機高 1.65 m、fy = 721.5 px', tx11, TOP + 2.25, W - M - tx11, 0.7, {fontSize: 12, color: MUTE});
box(s, [{text: '對照 GEMO3D 在 KITTI 的誤差', options: {bold: true, breakLine: true}},
  {text: '5–40 m 平均誤差 12.88 m（歷史預測）', options: {breakLine: true}},
  {text: `實測角度差在 40 m 只造成 ${Math.abs(zerr(DIFF, 40)).toFixed(1)} m → 不是主因`, options: {}}],
  tx11, TOP + 3.2, W - M - tx11, 1.5, {fontSize: 14});

// 12 結論
s = slide('結論：依郭老師的標準，屬於「地平線差不多」',
  `結論有四點。第一，量法可信，CARLA 已知角度的誤差在 ${maxValErr.toFixed(2)} 度以內。` +
  `第二，學姊 CARLA 和 KITTI 的地平線高度幾乎一樣，平均只差 ${Math.abs(DIFFPX).toFixed(1)} 個像素，${sg(DIFF)} 度。` +
  '第三，照郭老師的判讀標準，這屬於「地平線差不多」，代表 KITTI 相機的初始俯仰角不是 GEMO3D 在 KITTI 誤差大的原因，不需要再花時間在靜態角度校正上。' +
  `第四，KITTI 張與張之間有 ${KA.tsd.toFixed(2)} 度的變化，這是行駛中的動態俯仰，在遠距離還是會有幾公尺的影響。` +
  `限制是 KITTI 目前只有 ${KA.n} 張、同一組 calib，而且還在人工確認。`);
bullets(s, [
  `量法可信：CARLA 已知角度的最大誤差 ${maxValErr.toFixed(2)}°`,
  `學姊 CARLA 與 KITTI 地平線幾乎相同：差 ${sg(DIFFPX, 1)} px、${sg(DIFF)}°`,
  '依郭老師標準屬於「差不多」：初始俯仰角不是 GEMO3D 在 KITTI 誤差大的原因',
  `KITTI 張間變化 ±${KA.tsd.toFixed(2)}°（動態俯仰），遠距離仍有數公尺影響`,
  `限制：KITTI 僅 ${KA.n} 張、同一組 calib；數值為自動偵測，人工確認中`,
], M + 0.3, TOP + 0.3, CW - 0.6, 4.8);

// 13 下一步
s = slide('下一步',
  '依照郭老師的判讀，接下來不在靜態角度上花時間，改查其他誤差來源。第一優先是用同樣的設定重新跑 KITTI 推論，因為之前的十二點八八公尺是歷史預測，設定沒有完全對齊。' +
  '同時補齊學姊論文裡各車型平均高度的文獻出處，並檢查焦距尺度。' +
  '第二，KITTI 張與張之間的動態俯仰，可以接上俊祥的車道線坡度方法，逐幀估計角度，再接到 GEMO3D 的校正層。' +
  '第三，完成人工確認，並加入 KITTI 其他錄製日期的影像。最後，這些會寫進十二月的國科會計畫書，包含真實道路的驗證流程。');
bullets(s, [
  '查 KITTI 誤差的其他來源：同設定重新推論、車型高度先驗（補文獻出處）、焦距尺度',
  '動態俯仰：接俊祥的車道線坡度方法逐幀估計角度，再接 GEMO3D 校正層',
  '完成 KITTI 人工確認，加入其他錄製日期（不同 calib）的影像',
  '寫入 12 月國科會計畫書：方法、校正流程與 KITTI／實拍驗證步驟',
], M + 0.3, TOP + 0.3, CW - 0.6, 4.8);

fs.writeFileSync(path.join(DIR, '講稿.md'), '# 1206 進度報告 講稿\n\n數字為自動偵測、KITTI 尚未逐張人工確認；確認後更新 CSV 並重跑 build_report.cjs 會同步更新。\n\n' +
  SCRIPT.map(([t, n], i) => `## 第 ${i + 1} 頁　${t}\n\n${n}\n`).join('\n'));
pres.writeFile({fileName: path.join(DIR, 'GEMO3D_1206_地平線報告.pptx')}).then(f => console.log('wrote', f, JSON.stringify({SA, KA, DIFF, DIFFPX, maxValErr})));
