// 1206 進度報告：CARLA 與 KITTI 相機俯仰角比較（地平線驗證）
// 用法：NODE_PATH=<含 pptxgenjs 的 node_modules> node build_report.cjs
// 數字來源：results/horizon_vp_tool/auto_measurements.csv、distance_error.csv（自動偵測，尚未逐張人工確認）
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const DIR = __dirname;
const ROOT = path.resolve(DIR, '../..');
const FONT = '新細明體';
const INK = '1A1A1A', HEAD = '2E5E7E', ROW1 = 'D6DEE6', ROW2 = 'EBEFF3', MUTE = '595959';

// ---------- 讀數據 ----------
const csv = fs.readFileSync(path.join(ROOT, 'results/horizon_vp_tool/auto_measurements.csv'), 'utf8').trim().split('\n');
const head = csv[0].split(',');
const rows = csv.slice(1).map(l => { const v = l.split(','); const o = {}; head.forEach((h, i) => o[h] = v[i]); return o; });
const carla = rows.filter(r => r.dataset === 'CARLA');
const kitti = rows.filter(r => r.dataset === 'KITTI');
const c0 = carla.find(r => Number(r.pitch_up_gt_deg) === 0);
const th = r => Number(r.pitch_up_est_deg), vy = r => Number(r.horizon_y_px);
const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
const sd = a => { const m = mean(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
const kth = kitti.map(th), kvy = kitti.map(vy);
const S = {
  n: kitti.length, mean: mean(kth), sd: sd(kth), min: Math.min(...kth), max: Math.max(...kth),
  vmean: mean(kvy), vsd: sd(kvy), c0: th(c0), c0v: vy(c0),
  maxErr: Math.max(...carla.map(r => Math.abs(th(r) - Number(r.pitch_up_gt_deg)))),
};
S.diff = S.mean - S.c0;
S.diffPx = Math.abs(S.diff) * Math.PI / 180 * Number(c0.fy);
const sg = (x, d = 2) => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(d);
const ds = fs.readFileSync(path.join(ROOT, 'results/horizon_vp_tool/distance_error.csv'), 'utf8').trim().split('\n').slice(1)
  .map(l => l.split(',').map(Number));  // delta_deg,z_true,z_est,err_m,err_pct,shift_px
const err = (d, z) => ds.find(r => Math.abs(r[0] - d) < 1e-9 && r[1] === z)[3];

// ---------- 版面 ----------
const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';  // 13.33 x 7.5 in
pres.title = '1206 進度報告';
const W = 13.33;
const SCRIPT = [];

function slide(title, notes) {
  const s = pres.addSlide();
  s.background = {color: 'FFFFFF'};
  if (title) s.addText(title, {x: 0.6, y: 0.35, w: W - 1.2, h: 0.85, fontFace: FONT, fontSize: 32, color: INK, align: 'center', isTextBox: true});
  s.addNotes(notes);
  SCRIPT.push([title || '封面', notes]);
  return s;
}
function bullets(s, items, o) {
  s.addText(items.map((t, i) => ({text: t, options: {bullet: true, breakLine: i < items.length - 1}})),
    Object.assign({fontFace: FONT, fontSize: 22, color: INK, paraSpaceAfter: 10, valign: 'top', isTextBox: true}, o));
}
function note(s, t, y, o = {}) {
  s.addText(t, Object.assign({x: 0.6, y, w: W - 1.2, h: 0.45, fontFace: FONT, fontSize: 15, color: MUTE, isTextBox: true}, o));
}
function table(s, data, o) {
  const body = data.map((r, i) => r.map(c => ({text: String(c), options: {
    fill: {color: i === 0 ? HEAD : (i % 2 ? ROW1 : ROW2)}, color: i === 0 ? 'FFFFFF' : INK,
    bold: i === 0 || (o.boldRows || []).includes(i), align: 'center', valign: 'middle', fontFace: FONT,
  }})));
  s.addTable(body, Object.assign({border: {type: 'solid', pt: 0.75, color: 'FFFFFF'}, fontSize: 16}, o));
}

// 1 封面
let s = slide(null,
  '各位老師好，這週我報告的是郭老師上次提的問題：CARLA 和 KITTI 的相機，一開始的俯仰角到底有沒有不一樣。' +
  '我用地平線的位置來比較這件事，等一下會先說方法，再看結果，最後說下一步。');
s.addText('1206 進度報告', {x: 0.6, y: 2.3, w: W - 1.2, h: 1.2, fontFace: FONT, fontSize: 48, color: INK, align: 'center', isTextBox: true});
s.addText('CARLA 與 KITTI 相機俯仰角比較：地平線驗證', {x: 0.6, y: 3.6, w: W - 1.2, h: 0.7, fontFace: FONT, fontSize: 26, color: MUTE, align: 'center', isTextBox: true});

// 2 本週進度
s = slide('本週進度',
  '這週做了四件事。第一，照郭老師的建議，用地平線來比 CARLA 零度和 KITTI 的相機角度。' +
  '第二，因為 KITTI 沒有角度的真值，所以我先用 CARLA 五個已知角度的影像，確認這個量法是準的。' +
  '第三，挑了 KITTI 十三張平坦、筆直的道路影像來量。第四，把量到的角度差換算成距離誤差，看看影響有多大。');
bullets(s, [
  '依郭老師建議，用「地平線位置」比較 CARLA 0° 與 KITTI 的相機俯仰角',
  '先用 CARLA 五個已知角度（−10°～+10°）驗證量測方法',
  `量測 KITTI ${S.n} 張平坦直路影像`,
  '把角度落差換算成距離估算誤差',
], {x: 1.2, y: 1.6, w: W - 2.4, h: 4.5});

// 3 驗證想法
s = slide('驗證想法：看地平線在影像中的高度',
  '先說為什麼看地平線。相機往上抬，畫面裡的地平線就會往下移；相機往下低頭，地平線就往上移。' +
  '如果相機是完全水平的，地平線會剛好落在光心高度 cy 這一列，cy 是 calib 檔裡給的固定值。' +
  `所以只要量到地平線在第幾列像素，就可以用這個公式換算俯仰角。CARLA 和 KITTI 這批影像的 fy、cy 都一樣，所以像素位置可以直接比。` +
  '老師的想法是：如果 KITTI 的相機本身有傾斜，它的地平線就會和 CARLA 零度不在同一個高度。');
bullets(s, [
  '相機往上抬 → 地平線在畫面中往下移；往下俯 → 地平線往上移',
  '相機水平（0°）時，地平線剛好在光心高度 cy（calib 給定）',
  '若 KITTI 相機本身有俯仰角，地平線會和 CARLA 0° 不在同一高度',
], {x: 0.9, y: 1.5, w: 7.2, h: 4.0, fontSize: 20});
s.addText([
  {text: '俯仰角換算', options: {bold: true, breakLine: true}},
  {text: 'θ = arctan( (v − cy) / fy )', options: {breakLine: true}},
  {text: ' ', options: {breakLine: true}},
  {text: 'v ：量到的地平線高度（px）', options: {breakLine: true}},
  {text: `cy：光心高度 = ${Number(c0.cy).toFixed(1)} px`, options: {breakLine: true}},
  {text: `fy：焦距 = ${Number(c0.fy).toFixed(1)} px`, options: {breakLine: true}},
  {text: 'θ > 0 抬頭，θ < 0 低頭', options: {}},
], {x: 8.4, y: 1.6, w: 4.3, h: 2.4, fontFace: FONT, fontSize: 18, color: INK, fill: {color: ROW2}, margin: 0.25, valign: 'top', isTextBox: true});
note(s, 'CARLA 與 KITTI 這批影像的 fy、cy 相同，所以地平線的像素位置可以直接比較。', 4.7);

// 4 量測方法
s = slide('量測方法：用兩條道路邊線求滅點',
  '這是實際量法。在平坦筆直的路上，左右兩條道路邊線在現實中是平行的，拍成照片後會在遠方交在一點，這個點叫滅點。' +
  '滅點所在的那一列就是地平線，圖上綠色的線。紫色虛線是光心高度 cy。' +
  '兩條線目前是程式自動偵測的，用的是路緣、白線或護欄這種和道路平行的直線。這個方法只用影像幾何，沒有用到 GEMO3D 的偵測結果。');
s.addImage({path: path.join(DIR, 'fig_method.png'), x: 0.6, y: 1.35, w: W - 1.2, h: (W - 1.2) * 685 / 2190});
bullets(s, [
  '左右道路邊線在現實中平行，影像中延長後交於一點（滅點）',
  '滅點所在的高度就是地平線，再和光心高度 cy 比較',
  '只用影像幾何，未使用 GEMO3D 的偵測結果；線由程式自動偵測',
], {x: 0.9, y: 5.4, w: W - 1.8, h: 1.7, fontSize: 18, paraSpaceAfter: 4});

// 5 方法驗證
const vt = [['CARLA 設定角度', '量到的角度', '誤差']];
carla.slice().sort((a, b) => a.pitch_up_gt_deg - b.pitch_up_gt_deg).forEach(r =>
  vt.push([sg(Number(r.pitch_up_gt_deg), 0) + '°', sg(th(r)) + '°', sg(th(r) - Number(r.pitch_up_gt_deg)) + '°']));
s = slide('方法驗證：CARLA 五個已知角度',
  'KITTI 沒有角度真值，所以要先確認這個量法本身準不準。這裡用的是 CARLA 裡相機設成負十度到正十度的五組影像，這些角度是我們自己設定的，等於有標準答案。' +
  `表上可以看到，量到的角度和設定的角度都很接近，最大誤差是 ${S.maxErr.toFixed(2)} 度，大約一點四個像素。` +
  '所以這個方法量角度是可信的，誤差大概在零點一度左右。這裡的真值是角度，不是距離。');
table(s, vt, {x: 2.4, y: 1.5, w: 8.5, h: 3.6, fontSize: 20, colW: [3.0, 2.9, 2.6]});
note(s, `最大誤差 ${S.maxErr.toFixed(2)}°（約 1.4 px）。真值是 CARLA 生成資料時設定的相機角度，不是距離。`, 5.5, {fontSize: 18, color: INK, align: 'center'});

// 6 CARLA 0° vs KITTI
const kEx = kitti.find(r => r.image === '005727');
s = slide('結果：CARLA 0° 與 KITTI 的地平線位置',
  `上面是 CARLA 相機設定零度，下面是 KITTI 的一張平直路段。綠色是量到的地平線，紫色虛線是光心高度。` +
  `CARLA 的地平線在 ${S.c0v.toFixed(1)} 像素，KITTI 這張在 ${vy(kEx).toFixed(1)} 像素，只差大約 ${(+S.c0v.toFixed(1) - +vy(kEx).toFixed(1)).toFixed(1)} 個像素，兩條線在圖上幾乎重疊。` +
  '換成角度，兩者都非常接近零度。這張是 KITTI 裡最接近平均值的一張，下一頁會看全部十三張。');
s.addImage({path: path.join(DIR, 'fig_carla_vs_kitti.png'), x: 0.9, y: 1.25, w: 8.4, h: 8.4 * 1420 / 2070});
s.addText([
  {text: 'CARLA 0°', options: {bold: true, breakLine: true}},
  {text: `地平線 ${S.c0v.toFixed(1)} px`, options: {breakLine: true}},
  {text: `俯仰角 ${sg(S.c0)}°`, options: {breakLine: true}},
  {text: ' ', options: {breakLine: true}},
  {text: 'KITTI 005727', options: {bold: true, breakLine: true}},
  {text: `地平線 ${vy(kEx).toFixed(1)} px`, options: {breakLine: true}},
  {text: `俯仰角 ${sg(th(kEx))}°`, options: {breakLine: true}},
  {text: ' ', options: {breakLine: true}},
  {text: `相差約 ${(+S.c0v.toFixed(1) - +vy(kEx).toFixed(1)).toFixed(1)} px`, options: {bold: true, breakLine: true}},
  {text: '綠線與紫線幾乎重疊', options: {}},
], {x: 9.6, y: 1.6, w: 3.2, h: 4.6, fontFace: FONT, fontSize: 18, color: INK, valign: 'top', isTextBox: true});

// 7 KITTI 13 張角度
s = slide(`結果：KITTI ${S.n} 張的俯仰角`,
  `這張圖是每一張影像量到的俯仰角，橫軸是影像編號，縱軸是角度，單位是度，正的是抬頭、負的是低頭。最左邊那一根是 CARLA 零度。` +
  `KITTI 十三張大多落在正負零點三度以內，平均是 ${sg(S.mean)} 度，標準差 ${S.sd.toFixed(2)} 度。` +
  `和 CARLA 零度比，平均只差 ${sg(S.diff)} 度，大約 ${S.diffPx.toFixed(1)} 個像素，比 KITTI 自己張與張之間的變化還小。` +
  '有幾張比較負，像 002907、005210，可能是路面有一點坡度或車身晃動，這部分還要逐張確認。');
s.addChart(pres.charts.BAR, [{name: '俯仰角', labels: ['CARLA 0°', ...kitti.map(r => r.image)], values: [S.c0, ...kth].map(x => +x.toFixed(2))}], {
  x: 0.6, y: 1.3, w: 8.6, h: 5.4, barDir: 'col', chartColors: [HEAD], barGapWidthPct: 60,
  showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: '+0.00;-0.00;0.00', dataLabelFontSize: 10, dataLabelFontFace: FONT, dataLabelColor: INK,
  valAxisMinVal: -0.7, valAxisMaxVal: 0.5, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: '0.0', valAxisLabelFontSize: 11, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 11, catAxisLabelFontFace: FONT, catAxisLabelRotate: -45, catAxisLabelPos: 'low',
  showValAxisTitle: true, valAxisTitle: '相機俯仰角（度，正＝抬頭）', valAxisTitleFontSize: 13, valAxisTitleFontFace: FONT,
  showCatAxisTitle: true, catAxisTitle: '影像（最左為 CARLA 0°，其餘為 KITTI）', catAxisTitleFontSize: 13, catAxisTitleFontFace: FONT,
  valGridLine: {color: 'D9D9D9', size: 0.75}, catGridLine: {style: 'none'}, showLegend: false,
});
table(s, [['項目', '數值'],
  ['KITTI 平均', sg(S.mean) + '°'], ['KITTI 標準差', S.sd.toFixed(2) + '°'],
  ['KITTI 範圍', `${sg(S.min)}° ～ ${sg(S.max)}°`], ['CARLA 0°', sg(S.c0) + '°'],
  ['平均差（KITTI − CARLA）', `${sg(S.diff)}°（約 ${S.diffPx.toFixed(1)} px）`]],
  {x: 9.4, y: 1.6, w: 3.4, h: 3.2, fontSize: 13, colW: [1.7, 1.7], boldRows: [5]});
note(s, '平均差小於 KITTI 本身的標準差，看不出兩者的安裝俯仰角有明顯不同。', 5.1, {x: 9.4, w: 3.4, h: 1.2, fontSize: 15, color: INK});

// 8 逐張數據表
const dt = [['資料集', '影像', '地平線 v (px)', 'v / H (%)', '俯仰角 θ (°)', '與 CARLA 0° 差 (°)']];
dt.push(['CARLA 0°', c0.image, S.c0v.toFixed(1), Number(c0.relative_height_pct).toFixed(2), sg(S.c0), '—']);
kitti.forEach(r => dt.push(['KITTI', r.image, vy(r).toFixed(1), Number(r.relative_height_pct).toFixed(2), sg(th(r)), sg(th(r) - S.c0)]));
dt.push(['KITTI 平均', `n = ${S.n}`, S.vmean.toFixed(1), (S.vmean / 375 * 100).toFixed(2), sg(S.mean), sg(S.diff)]);
dt.push(['KITTI 標準差', '', S.vsd.toFixed(1), (S.vsd / 375 * 100).toFixed(2), S.sd.toFixed(2), '']);
s = slide('逐張數據',
  '這頁是完整的數據表，方便之後查。地平線 v 是滅點的像素高度，影像最上面是零；v 除以 H 是它佔影像高度的百分比，H 是 375；' +
  '俯仰角是用前面的公式換算的；最後一欄是每張減掉 CARLA 零度的角度。最下面兩列是 KITTI 的平均和標準差。' +
  '要說明的是，這些數字目前是自動偵測的結果，我還在逐張人工確認，確認完數字可能會有小幅變動。');
table(s, dt, {x: 1.4, y: 1.15, w: 10.5, rowH: 0.27, fontSize: 11, margin: 0.02, colW: [1.7, 1.3, 1.9, 1.7, 1.9, 2.0], boldRows: [dt.length - 2, dt.length - 1]});
note(s, `v：地平線（滅點）的垂直像素座標，影像上緣為 0；H = 375；θ = arctan((v − cy)/fy)，cy = ${Number(c0.cy).toFixed(1)}、fy = ${Number(c0.fy).toFixed(1)}。數值為自動偵測，尚未逐張人工確認。`, 5.9, {fontSize: 11, h: 0.35});

// 9 距離誤差換算
s = slide('角度落差會造成多少距離誤差',
  '最後看這個角度差有多大影響。假設相機高度一點六五公尺，模型以為相機是水平的，但實際上差了這些角度，算出來的距離會差多少。' +
  `我們量到的平均差是 ${sg(S.diff)} 度，在四十公尺大約只差兩公尺多；如果真的差到一度，四十公尺就會差將近十二公尺。` +
  '而 GEMO3D 之前在 KITTI 五到四十公尺的平均誤差是十二點八八公尺，所以這麼小的角度差，解釋不了那麼大的誤差。' +
  '不過 KITTI 張與張之間零點二八度的變化，在遠距離也會造成幾公尺的誤差，這比較像是行駛中的動態俯仰。');
table(s, [['角度落差', '20 m', '40 m', '60 m'],
  [`${sg(-0.13)}°（KITTI 平均差）`, sg(err(-0.13, 20), 1) + ' m', sg(err(-0.13, 40), 1) + ' m', sg(err(-0.13, 60), 1) + ' m'],
  ['−0.28°（KITTI 標準差）', sg(err(-0.28, 20), 1) + ' m', sg(err(-0.28, 40), 1) + ' m', sg(err(-0.28, 60), 1) + ' m'],
  ['+1.0°（對照）', sg(err(1.0, 20), 1) + ' m', sg(err(1.0, 40), 1) + ' m', sg(err(1.0, 60), 1) + ' m']],
  {x: 1.6, y: 1.5, w: 10.1, h: 2.6, fontSize: 18, colW: [4.1, 2.0, 2.0, 2.0]});
bullets(s, [
  '假設相機高 1.65 m、fy = 721.5 px，模型以為相機水平；正值＝估太遠，負值＝估太近',
  'GEMO3D 過去在 KITTI 5–40 m 的平均誤差為 12.88 m（歷史預測，推論設定未完全對齊）',
  '平均差 −0.13° 在 40 m 只造成約 2.3 m，無法解釋 12.88 m 的誤差',
], {x: 1.2, y: 4.5, w: W - 2.4, h: 2.4, fontSize: 18, paraSpaceAfter: 6});

// 10 結論
s = slide('結論',
  '結論有三點。第一，滅點量法在 CARLA 已知角度上誤差在零點一一度以內，可以用。' +
  `第二，CARLA 零度和 KITTI 的地平線幾乎在同一個位置，平均只差 ${sg(S.diff)} 度，代表 KITTI 相機的安裝角和 CARLA 零度沒有明顯差異，符合郭老師說的「如果相近，就不是 KITTI 安裝角的問題」。` +
  '第三，所以 GEMO3D 在 KITTI 誤差變大，主要原因應該不在初始俯仰角，要往其他方向找。' +
  '限制是目前只有同一組 calib 的十三張，而且還在人工確認中。');
bullets(s, [
  `量測方法可信：CARLA 已知角度的最大誤差 ${S.maxErr.toFixed(2)}°`,
  `CARLA 0° 與 KITTI 的地平線幾乎相同：平均差 ${sg(S.diff)}°（約 ${S.diffPx.toFixed(1)} px），小於 KITTI 張間差異 ${S.sd.toFixed(2)}°`,
  'KITTI 相機的初始安裝俯仰角與 CARLA 0° 無明顯差異',
  'GEMO3D 在 KITTI 誤差大，主因應不在初始俯仰角',
  `限制：KITTI 僅 ${S.n} 張、同一組 calib；數值為自動偵測，人工確認中`,
], {x: 1.2, y: 1.5, w: W - 2.4, h: 5.2, fontSize: 21});

// 11 下一步
s = slide('下一步',
  '接下來有四件事。第一，把十八張逐張人工確認完，鎖定可以引用的數字。' +
  '第二，增加 KITTI 其他錄製日期的影像，確認不是只有這一段路的結果。' +
  '第三，KITTI 的誤差既然不是初始角度造成的，要先做同設定的 KITTI 重新推論，再檢查車型和尺寸先驗、焦距尺度這些可能原因。' +
  '第四，行駛中的動態俯仰，像加減速和坡道，還是可能有影響，這部分可以接到之後車道線坡度的方法。');
bullets(s, [
  '完成 18 張影像的人工逐張確認，鎖定數字',
  '擴大 KITTI 樣本：涵蓋其他錄製日期（不同 calib），每組至少 10 張',
  '查 KITTI 誤差的其他原因：同設定重新推論、車型與尺寸先驗、焦距尺度',
  '動態俯仰（加減速、坡道）：用連續序列逐幀量角度，之後接車道線坡度方法',
], {x: 1.2, y: 1.5, w: W - 2.4, h: 5.0, fontSize: 21});

fs.writeFileSync(path.join(DIR, '講稿.md'), '# 1206 進度報告 講稿\n\n數字為自動偵測、尚未逐張人工確認；確認後重跑 build_report.cjs 會同步更新。\n\n' +
  SCRIPT.map(([t, n], i) => `## 第 ${i + 1} 頁　${t}\n\n${n}\n`).join('\n'));
pres.writeFile({fileName: path.join(DIR, 'GEMO3D_1206_地平線報告.pptx')}).then(f => console.log('wrote', f));
