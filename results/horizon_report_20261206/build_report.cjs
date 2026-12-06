// 1206 進度報告：依郭老師建議比較「學姊 CARLA 影像」與「KITTI 平坦路面」的地平線高度
// 用法：NODE_PATH=<含 pptxgenjs 的 node_modules> node build_report.cjs
// 數字來源（自動偵測，KITTI 尚未逐張人工確認）：
//   ../horizon_vp_tool/auto_measurements.csv（KITTI 13 張、CARLA 已知角度 5 張）
//   ./senior_carla_horizon.csv（學姊 CARLA 四組 776 張）
// 圖由 make_horizon_report_figures.py、make_senior_776_sheets.py 產生
// 文字中的 **…** 會變成紅色粗體（重點數字）
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const DIR = __dirname;
const ROOT = path.resolve(DIR, '../..');
const FONT = '微軟正黑體';
const INK = '1A1A1A', HEAD = '2E5E7E', ROW1 = 'D6DEE6', ROW2 = 'EBEFF3', MUTE = '595959', BOX = 'F2F4F7', RED = 'C00000', HL = 'FBE5E5';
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
const GROUPS = [['sed', 'Sedan：Dodge Charger'], ['sed_lincoln', 'Sedan：Lincoln MKZ'], ['suv', 'SUV：Audi e-tron'], ['com', '小型車：Mini Cooper']];
const SG = Object.fromEntries(GROUPS.map(([k]) => [k, grp(senior.filter(r => r.set === k))]));
const SA = grp(senior), KA = grp(kitti);
const DIFF = KA.t - SA.t, DIFFPX = KA.v - SA.v;
const maxValErr = Math.max(...carlaVal.map(r => Math.abs(num(r, 'pitch_up_est_deg') - num(r, 'pitch_up_gt_deg'))));
const zerr = (d, z) => 1.65 / Math.tan(Math.atan(1.65 / z) + d * Math.PI / 180) - z;
const nBig = kitti.filter(r => Math.abs(num(r, 'pitch_up_est_deg')) > 0.3).length;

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
// '**x**' → 紅色粗體；回傳 runs
function rich(str, o = {}) {
  return str.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map(p => p.startsWith('**')
    ? {text: p.slice(2, -2), options: Object.assign({}, o, {bold: true, color: RED})}
    : {text: p, options: Object.assign({}, o)});
}
// 多段文字：每段可為字串（支援 **）或 {t, o}
function paras(items, base = {}) {
  const runs = [];
  items.forEach((it, i) => {
    const t = typeof it === 'string' ? it : it.t, o = Object.assign({}, base, typeof it === 'string' ? {} : it.o);
    const rs = rich(t, o);
    rs.slice(1).forEach(r => { delete r.options.bullet; });  // 同段後續片段不另起段落
    if (i < items.length - 1) rs[rs.length - 1].options.breakLine = true;
    runs.push(...rs);
  });
  return runs;
}
function text(s, t, x, y, w, h, o = {}) {
  s.addText(typeof t === 'string' ? rich(t) : t, Object.assign({x, y, w, h, fontFace: FONT, fontSize: 16, color: INK, valign: 'top', margin: 0, isTextBox: true}, o));
}
function bullets(s, items, x, y, w, h, o = {}) {
  text(s, paras(items, {bullet: {indent: 18}}), x, y, w, h, Object.assign({fontSize: 22, paraSpaceAfter: 18}, o));
}
function img(s, f, x, y, w, h, align = 'c') {
  const [pw, ph] = pngSize(f); const r = Math.min(w / pw, h / ph); const iw = pw * r, ih = ph * r;
  const ix = align === 'c' ? x + (w - iw) / 2 : x;
  s.addImage({path: path.join(DIR, f), x: ix, y, w: iw, h: ih});
  return {x: ix, y, w: iw, h: ih};
}
// o.boldRows：粗體列；o.redRows：紅字＋淡紅底（重點列）；o.leftCols：靠左欄
function table(s, data, o) {
  const bold = o.boldRows || [], red = o.redRows || [], left = o.leftCols || [];
  delete o.boldRows; delete o.redRows; delete o.leftCols;
  const body = data.map((r, i) => r.map((c, j) => ({text: String(c), options: {
    fill: {color: i === 0 ? HEAD : red.includes(i) ? HL : (i % 2 ? ROW1 : ROW2)},
    color: i === 0 ? 'FFFFFF' : red.includes(i) ? RED : INK,
    bold: i === 0 || bold.includes(i) || red.includes(i), align: left.includes(j) && i > 0 ? 'left' : 'center', valign: 'middle', fontFace: FONT,
  }})));
  s.addTable(body, Object.assign({border: {type: 'solid', pt: 0.75, color: 'FFFFFF'}, fontSize: 14, margin: 0.05}, o));
}
function box(s, items, x, y, w, h, o = {}) {
  text(s, paras(items), x, y, w, h, Object.assign({fill: {color: BOX}, margin: 0.15, fontSize: 15}, o));
}

// 1 封面
let s = slide(null,
  '各位老師好，我報告這週的進度。這週主要是照郭老師上次給的建議，把學姊 CARLA 的影像跟 KITTI 平坦路面的影像拿來比地平線高度，' +
  '看兩邊相機一開始的俯仰角到底有沒有不一樣。');
text(s, '1206 進度報告', M, 2.4, CW, 1.1, {fontSize: 44, bold: true, align: 'center', valign: 'middle'});
text(s, 'CARLA 與 KITTI 相機俯仰角比較：地平線高度驗證', M, 3.6, CW, 0.7, {fontSize: 24, color: MUTE, align: 'center', valign: 'middle'});

// 2 本週進度（兩件事）
s = slide('本週進度',
  '這週主要做兩件事。' +
  `第一件是郭老師上次建議的快速驗證：拿學姊 CARLA 的影像跟 KITTI 平坦路面的影像，看地平線高度差多少。學姊的影像我全部 ${SA.n} 張都量了，KITTI 挑了 ${KA.n} 張平坦的直路。` +
  `結果先講，兩邊只差 ${Math.abs(DIFFPX).toFixed(1)} 個像素，大概 ${Math.abs(DIFF).toFixed(2)} 度，基本上差不多，等一下會一頁一頁說明。` +
  '第二件是張英超老師給我看的國科會計畫書，表 14 那邊要放 GEMO3D 在 KITTI 的結果。之前的 KITTI 數字是舊的、設定沒有對齊，所以我先把同樣設定重新跑 KITTI 的程式準備好了，還沒有跑，這個之後再跟老師報告。');
text(s, paras([
  {t: '一、郭老師的建議：學姊 CARLA 影像 vs. KITTI 平坦路面的地平線高度', o: {bold: true, fontSize: 22}},
  {t: `量了學姊 CARLA 全部 ${SA.n} 張、KITTI ${KA.n} 張平坦直路`, o: {fontSize: 19, bullet: {indent: 18}}},
  {t: `結果：兩邊只差 **${Math.abs(DIFFPX).toFixed(1)} px（${sg(DIFF)}°）**，屬於「差不多」`, o: {fontSize: 19, bullet: {indent: 18}}},
  {t: ' ', o: {fontSize: 12}},
  {t: '二、張英超老師的國科會計畫書：表 14 的 KITTI 結果', o: {bold: true, fontSize: 22}},
  {t: '舊的 KITTI 數字設定沒對齊，已準備同設定重新推論的程式', o: {fontSize: 19, bullet: {indent: 18}}},
  {t: '還沒執行，之後再報告', o: {fontSize: 19, bullet: {indent: 18}}},
]), M + 0.3, TOP + 0.35, CW - 0.6, 4.8, {paraSpaceAfter: 12});

// 3 判讀標準
s = slide('郭老師的建議：先比較地平線高度',
  '郭老師上次用拍照來比喻：鏡頭往下低頭，畫面裡的地平線就會往上跑；鏡頭往上抬頭，地平線就往下跑，就像上面這三張。' +
  '所以只要看兩個資料集的地平線高度，就知道兩邊相機角度有沒有差。' +
  '老師給的判斷方式是這樣：如果差很多，就代表角度真的不一樣，後面做角度校正就有根據；如果差不多，就代表問題不在角度，要趕快去找別的原因。');
img(s, 'fig_concept.png', M, TOP, CW, 2.55);
const bw = (CW - 0.4) / 2;
box(s, [{t: '情況一：地平線高度差很多', o: {bold: true}}, '→ 兩邊相機俯仰角確實不同', '→ 可以解釋 KITTI 誤差大，角度校正有根據'], M, 4.35, bw, 1.35, {fontSize: 17});
box(s, [{t: '情況二：地平線高度差不多', o: {bold: true}}, '→ 問題不在相機俯仰角', '→ 不再花時間在角度，轉查其他誤差原因'], M + bw + 0.4, 4.35, bw, 1.35, {fontSize: 17});
text(s, 'GEMO3D 假設相機和路面平行；學姊的 CARLA 訓練資料相機是 0°，KITTI 的相機角度沒有公布。', M, 6.05, CW, 0.5, {fontSize: 15, color: MUTE});

// 4 名詞與量法
s = slide('先講名詞：地平線高度是「位置」，不是距離',
  '先講一下我怎麼量，還有幾個名詞。在平坦的直路上，左右兩條路邊線其實是平行的，可是拍成照片以後，往遠處延長會交在一點，這個點叫滅點。滅點在照片的第幾列像素，就是地平線高度 v。' +
  '這邊要特別講，v 是在照片裡的位置，單位是像素，從照片最上面往下數，不是距離。照片總共 375 列，就是 H，所以 v 除以 H 就是地平線在畫面裡大概幾成的高度。' +
  '紫色虛線 cy 是光心高度，意思是相機完全水平的時候，地平線應該會在這裡。cy 是從 calib 檔來的。' +
  'calib 是 KITTI 每張照片附的相機參數，裡面有焦距跟光心位置，但沒有相機對路面的角度，所以 KITTI 的角度要我們自己量。' +
  'v 跟 cy 差多少，套最下面那個公式就可以換成角度。大概一個像素是零點零八度。');
const f4 = img(s, 'fig_method.png', M, TOP, CW, 2.75);
table(s, [['名詞', '意思'],
  ['地平線高度 v（px）', '滅點在照片的第幾列像素，從最上面往下數；是位置，不是距離'],
  ['影像高度 H、v/H', 'H = 375 px（照片總共 375 列）；v/H＝地平線在畫面中的相對高度'],
  ['光心高度 cy（px）', `相機完全水平時，地平線應該在的位置；KITTI 與學姊 CARLA 都是 ${CY.toFixed(1)} px`],
  ['calib（相機參數檔）', `KITTI 每張附的相機內部參數：焦距 fy = ${FY.toFixed(1)} px、光心 cy；沒有相機對路面的角度`],
  ['俯仰角 θ（°）', 'θ = arctan((v − cy) / fy)；正＝抬頭，負＝低頭；1 px ≈ 0.08°']],
  {x: M, y: f4.y + f4.h + 0.2, w: CW, colW: [2.6, CW - 2.6], fontSize: 14, rowH: 0.34, leftCols: [1]});

// 5 學姊的 776 張
s = slide(`學姊的 CARLA 資料：四組共 ${SA.n} 張`,
  `學姊的訓練資料分四組，一共 ${SA.n} 張。四組的差別只在前面那台「被偵測的車」是什麼車型：兩組是轎車，一台 Dodge Charger、一台 Lincoln MKZ；一組是 SUV，Audi e-tron；一組是小車 Mini Cooper。` +
  '拍照的相機四組都一樣，我有去看每張的 meta 檔，相機高度都是 1.65 公尺，角度都是 0 度。' +
  '所以這四組照理說地平線都應該在光心附近，等一下結果也是這樣。' +
  '全部 776 張我也做成總覽圖，每張都畫了量到的地平線，老師如果想看可以直接打開。');
const f5 = img(s, 'fig_senior_groups.png', M, TOP, CW, 4.3);
table(s, [['組別（目標車）', ...GROUPS.map(([, n]) => n)],
  ['張數', ...GROUPS.map(([k]) => String(SG[k].n))],
  ['相機（meta 檔）', ...GROUPS.map(() => '高 1.65 m、0°')]],
  {x: M, y: f5.y + f5.h + 0.15, w: CW, colW: [2.1, ...Array(4).fill((CW - 2.1) / 4)], fontSize: 13, rowH: 0.3});
text(s, '776 張總覽：results/horizon_report_20261206/senior_776/（每組一張大圖，每張都畫地平線）', M, 6.95, CW, 0.3, {fontSize: 12, color: MUTE});

// 6 比較對象
s = slide('比較對象：KITTI 的角度是「要量的未知數」',
  '這頁回答「到底在比什麼」。學姊的訓練資料，相機是 0 度，這是已知的。KITTI 沒有公布相機角度，所以 KITTI 的角度就是我們要量的東西。' +
  '所以不是拿 CARLA 5 度去跟 CARLA 5 度比，而是把 KITTI 量出來的角度，跟學姊訓練用的 0 度比，看有沒有一樣。' +
  '那組負十到正十度的 CARLA，是我們自己設角度生成的，等於有標準答案，只是拿來檢查這個量法準不準，不是比較對象。');
table(s, [['資料', '相機俯仰角', '張數', '這次的用途'],
  ['學姊 CARLA 訓練資料（四種目標車）', '0°（meta 檔確認）', String(SA.n), '比較對象：GEMO3D 訓練時的相機'],
  ['KITTI 平坦直路', '未知（要量的）', String(KA.n), '比較對象：GEMO3D 測試時的相機'],
  ['CARLA 俯仰角實驗（11/29 生成）', '−10°、−5°、0°、+5°、+10°', String(carlaVal.length), '只用來檢查量法準不準']],
  {x: M, y: TOP + 0.1, w: CW, colW: [3.9, 3.0, 1.0, CW - 7.9], fontSize: 16, rowH: 0.6, leftCols: [0, 3]});
box(s, [{t: '比較方式', o: {bold: true}}, '量出 KITTI 的俯仰角 → 和學姊 CARLA 的 **0°** 比 → 照郭老師的標準看差多少'],
  M, 4.2, CW, 0.95, {fontSize: 18});

// 7 量法驗證
s = slide('先確認量法準不準：CARLA 已知角度',
  'KITTI 沒有角度的標準答案，所以要先確定這把尺是準的。左邊這張圖，橫軸是我們在 CARLA 設定的角度，縱軸是用地平線量出來的角度，點越貼近虛線就越準。' +
  `五個角度最大只差 ${maxValErr.toFixed(2)} 度，差不多一個多像素。` +
  `另外學姊 ${SA.n} 張，meta 寫 0 度，我們量出來平均 ${sg(SA.t)} 度，也很接近。所以這個量法的誤差大概在零點一度以內，可以拿來量 KITTI。`);
const f7 = img(s, 'fig_validation.png', M, TOP, 6.0, 5.4, 'l');
const vt = [['CARLA 設定', '量到', '誤差']];
carlaVal.forEach(r => vt.push([sg(num(r, 'pitch_up_gt_deg'), 0) + '°', sg(num(r, 'pitch_up_est_deg')) + '°', sg(num(r, 'pitch_up_est_deg') - num(r, 'pitch_up_gt_deg')) + '°']));
vt.push(['學姊資料 0°', sg(SA.t) + '°', sg(SA.t) + '°']);
const tx7 = f7.x + f7.w + 0.5;
table(s, vt, {x: tx7, y: TOP + 0.2, w: W - M - tx7, fontSize: 16, rowH: 0.45, boldRows: [vt.length - 1]});
text(s, `最大誤差 **${maxValErr.toFixed(2)}°**（約 1.4 px）→ 量法可信`, tx7, TOP + 0.5 + 0.47 * vt.length, W - M - tx7, 0.5, {fontSize: 17});

// 8 結果一
const s0 = senior.find(r => r.set === 'sed' && r.image === '000000'), k0 = kitti.find(r => r.image === '005727');
s = slide('結果一：兩邊的地平線都在光心附近',
  '先看兩張實際的照片。上面是學姊的 CARLA，下面是 KITTI 的一張平坦直路。綠線是量到的地平線，紫色虛線是光心，就是相機水平時地平線該在的位置。' +
  `可以看到兩張的綠線都幾乎跟紫線疊在一起，學姊這張 ${num(s0, 'horizon_y_px').toFixed(1)}、KITTI 這張 ${num(k0, 'horizon_y_px').toFixed(1)}，差不到一個像素。` +
  '也就是說，兩邊的相機看起來都差不多是水平的。不過這只是兩張，下一頁看全部的統計。');
const f8 = img(s, 'fig_senior_vs_kitti.png', M, TOP - 0.05, 8.6, 5.9, 'l');
const tx8 = f8.x + f8.w + 0.4;
text(s, paras([
  {t: '學姊 CARLA', o: {bold: true}},
  `地平線 ${num(s0, 'horizon_y_px').toFixed(1)} px`,
  `俯仰角 ${sg(num(s0, 'pitch_up_est_deg'))}°`, ' ',
  {t: 'KITTI 005727', o: {bold: true}},
  `地平線 ${num(k0, 'horizon_y_px').toFixed(1)} px`,
  `俯仰角 ${sg(num(k0, 'pitch_up_est_deg'))}°`, ' ',
  `光心 cy = ${CY.toFixed(1)} px`, ' ',
  '**兩張的綠線都貼著紫線**',
  '→ 兩邊相機都接近水平',
]), tx8, TOP + 0.4, W - M - tx8, 5, {fontSize: 17});

// 9 結果二
s = slide('結果二：全部平均，地平線幾乎一樣',
  '這張是全部的統計。橫軸是資料：左邊四組是學姊的，最右邊是 KITTI。縱軸是地平線在照片裡的位置，越上面就是照片越上方，右邊的軸是換算成角度。' +
  '淡淡的小點是每一張，大點是平均，上下的線是標準差，紫色虛線是光心。' +
  `學姊四組平均都在 172 到 173 像素，KITTI 平均 ${KA.v.toFixed(1)}，兩邊只差 ${Math.abs(DIFFPX).toFixed(1)} 個像素，換成角度是 ${Math.abs(DIFF).toFixed(2)} 度，幾乎一樣。` +
  `比較不一樣的是 KITTI 比較散，標準差 ${KA.tsd.toFixed(2)} 度，學姊的只有 ${SA.tsd.toFixed(2)} 度。這是因為真實道路車子會晃、路面也會有小起伏，這個等一下結論會再講。`);
const f9 = img(s, 'fig_horizon_compare.png', M, TOP, 7.3, 5.6, 'l');
const tx9 = f9.x + f9.w + 0.35;
const ct = [['資料', '地平線 v（px）', '俯仰角']];
GROUPS.forEach(([k, n]) => ct.push([n.replace('：', ' '), `${SG[k].v.toFixed(1)} ± ${SG[k].vsd.toFixed(1)}`, sg(SG[k].t) + '°']));
ct.push([`學姊全部（${SA.n} 張）`, `${SA.v.toFixed(1)} ± ${SA.vsd.toFixed(1)}`, sg(SA.t) + '°']);
ct.push([`KITTI（${KA.n} 張）`, `${KA.v.toFixed(1)} ± ${KA.vsd.toFixed(1)}`, sg(KA.t) + '°']);
ct.push(['KITTI − 學姊', `${sg(DIFFPX, 1)} px`, sg(DIFF) + '°']);
table(s, ct, {x: tx9, y: TOP + 0.15, w: W - M - tx9, colW: [2.15, 1.45, W - M - tx9 - 3.6], fontSize: 13, rowH: 0.45, boldRows: [5, 6], redRows: [7], leftCols: [0]});
text(s, '數值為平均 ± 標準差', tx9, TOP + 0.3 + 0.45 * ct.length, W - M - tx9, 0.4, {fontSize: 12, color: MUTE});
box(s, [{t: '怎麼讀這張圖', o: {bold: true}},
  {t: '縱軸是地平線在照片中的位置（px），不是距離', o: {bullet: true}},
  {t: '點落在紫色虛線（cy）上 → 相機水平', o: {bullet: true}},
  {t: `五組平均都貼著紫線：只差 **${Math.abs(DIFFPX).toFixed(1)} px**；KITTI 只是比較分散`, o: {bullet: true}}],
  M, TOP + 4.75, 7.3, 1.25, {fontSize: 14, paraSpaceAfter: 2});

// 10 結果三
s = slide(`結果三：KITTI ${KA.n} 張各自量到的角度`,
  'KITTI 本身沒有給角度，每張上面寫的角度是我們用地平線量出來的。' +
  `大部分都在正負零點三度以內，紅字這 ${nBig} 張低頭超過零點三度，像 002907、005210。這幾張可能那一段路有一點坡，或是車子剛好在煞車，我還要一張一張放大確認。` +
  '所以真實道路上，相機角度會在零點幾度之間一直變，這是動態的，跟固定的安裝角度不一樣。');
img(s, 'fig_kitti_gallery.png', M, TOP, CW, 4.3);
text(s, `每張上面是量到的俯仰角（正＝抬頭，負＝低頭），紅字為 |θ| > 0.3°。平均 **${sg(KA.t)}°**，標準差 **${KA.tsd.toFixed(2)}°**。`, M, 5.75, CW, 0.5, {fontSize: 16});

// 11 逐張數據表
s = slide('逐張數據：KITTI 和學姊 CARLA 平均差多少',
  '這頁是 KITTI 每一張的數字，給老師之後查。第一列是學姊 CARLA 的平均，當基準；下面每一列是 KITTI 一張照片。' +
  '最後一欄是跟學姊平均的差，接近 0 就代表跟學姊的相機角度一樣。紅色那列是 KITTI 的平均，只差零點零二度。' +
  '這些目前是程式自動偵測的，人工確認完可能會有一點點變動。');
const dt = [['影像', '地平線 v (px)', 'v / H (%)', '俯仰角 θ (°)', '與學姊 CARLA 差 (°)']];
dt.push([`學姊 CARLA 平均（${SA.n} 張）`, SA.v.toFixed(1), (SA.v / 375 * 100).toFixed(2), sg(SA.t), '基準']);
kitti.forEach(r => dt.push([`KITTI ${r.image}`, num(r, 'horizon_y_px').toFixed(1), num(r, 'relative_height_pct').toFixed(2), sg(num(r, 'pitch_up_est_deg')), sg(num(r, 'pitch_up_est_deg') - SA.t)]));
dt.push(['KITTI 平均', KA.v.toFixed(1), (KA.v / 375 * 100).toFixed(2), sg(KA.t), sg(DIFF)]);
dt.push(['KITTI 標準差', KA.vsd.toFixed(1), (KA.vsd / 375 * 100).toFixed(2), KA.tsd.toFixed(2), '']);
table(s, dt, {x: M, y: TOP - 0.05, w: 7.9, colW: [2.5, 1.4, 1.2, 1.3, 1.5], fontSize: 11, rowH: 0.3, boldRows: [1, dt.length - 1], redRows: [dt.length - 2], leftCols: [0]});
box(s, [{t: '怎麼看這張表', o: {bold: true}},
  {t: '地平線 v：照片中的第幾列像素（由上往下數），是位置不是距離', o: {bullet: true}},
  {t: `v 比 cy（${CY.toFixed(1)}）大 → 地平線偏下 → 相機抬頭（θ 為正）`, o: {bullet: true}},
  {t: '最後一欄接近 0 → 和學姊 CARLA 的相機角度一樣', o: {bullet: true}},
  {t: `KITTI 平均只差 **${sg(DIFF)}°**，約 **${Math.abs(DIFFPX).toFixed(1)} px**`, o: {bullet: true}}],
  M + 8.3, TOP + 0.1, CW - 8.3, 4.4, {fontSize: 15, paraSpaceAfter: 8});
text(s, '數值為自動偵測，人工逐張確認中。', M + 8.3, TOP + 4.7, CW - 8.3, 0.4, {fontSize: 13, color: MUTE});

// 12 距離誤差
s = slide('角度差會造成多少距離誤差',
  '那這個角度差，會讓距離估錯多少？我用相機高 1.65 公尺去算：模型以為相機是水平的，但實際歪了幾度，算出來的距離就會偏掉。橫軸是真實距離，縱軸是估錯多少，正的是估太遠。' +
  `黑線是我們量到的平均差 ${Math.abs(DIFF).toFixed(2)} 度，幾乎貼著零，到 40 公尺也才差 ${Math.abs(zerr(DIFF, 40)).toFixed(1)} 公尺。紅線是假設差一度，40 公尺就會差十幾公尺。` +
  'GEMO3D 之前在 KITTI 5 到 40 公尺平均誤差是 12.88 公尺，所以這麼大的誤差，不是相機一開始的角度造成的。' +
  `不過藍線是 KITTI 張跟張之間 ${KA.tsd.toFixed(2)} 度的變化，在 40 公尺大概會差 4 到 5 公尺，這是動態的部分，之後要處理。`);
const f12 = img(s, 'fig_distance_error.png', M, TOP, 7.4, 5.4, 'l');
const tx12 = f12.x + f12.w + 0.4;
table(s, [['角度差', '20 m', '40 m', '60 m'],
  [`${sg(DIFF)}°（實測）`, ...[20, 40, 60].map(z => sg(zerr(DIFF, z), 1))],
  [`±${KA.tsd.toFixed(2)}°（張間）`, ...[20, 40, 60].map(z => `${sg(zerr(KA.tsd, z), 1)}\n${sg(zerr(-KA.tsd, z), 1)}`)],
  ['±1°（對照）', ...[20, 40, 60].map(z => `${sg(zerr(1, z), 1)}\n${sg(zerr(-1, z), 1)}`)]],
  {x: tx12, y: TOP + 0.15, w: W - M - tx12, colW: [1.55, 1.05, 1.05, W - M - tx12 - 3.65], fontSize: 11, rowH: [0.4, 0.4, 0.55, 0.55], redRows: [1]});
text(s, '單位：公尺；正＝估太遠\n相機高 1.65 m、fy = 721.5 px', tx12, TOP + 2.25, W - M - tx12, 0.7, {fontSize: 12, color: MUTE});
box(s, [{t: '對照 GEMO3D 在 KITTI 的誤差', o: {bold: true}},
  '5–40 m 平均誤差 **12.88 m**（舊的歷史預測）',
  `實測角度差在 40 m 只造成 **${Math.abs(zerr(DIFF, 40)).toFixed(1)} m** → 不是主因`],
  tx12, TOP + 3.2, W - M - tx12, 1.5, {fontSize: 14});

// 13 結論與限制
s = slide('結論：照郭老師的標準，屬於「差不多」',
  `總結一下。第一，這個量法是準的，CARLA 已知角度最多差 ${maxValErr.toFixed(2)} 度。` +
  `第二，學姊 CARLA 跟 KITTI 的地平線幾乎一樣，只差 ${Math.abs(DIFFPX).toFixed(1)} 個像素、${Math.abs(DIFF).toFixed(2)} 度。` +
  '第三，照郭老師的標準，這是「差不多」的情況，所以 GEMO3D 在 KITTI 誤差大，不是相機一開始的角度造成的，我就不再花時間在固定角度的校正上。' +
  `第四，KITTI 每張之間會有大概 ${KA.tsd.toFixed(2)} 度的晃動，遠的地方還是會差幾公尺，這是之後可以處理的部分。` +
  `右邊是限制：KITTI 目前只有 ${KA.n} 張，而且都是同一天、同一組相機參數；數字是程式自動量的，還沒一張一張人工確認；還有之前那個 12.88 公尺是舊結果，設定沒對齊，要重新跑過才能確定誤差真正從哪裡來。`);
const lw = 7.3;
text(s, paras([
  `量法可信：CARLA 已知角度最大誤差 **${maxValErr.toFixed(2)}°**`,
  `學姊 CARLA 與 KITTI 地平線幾乎一樣：差 **${Math.abs(DIFFPX).toFixed(1)} px、${sg(DIFF)}°**`,
  '照郭老師標準屬於「差不多」→ **相機初始俯仰角不是 KITTI 誤差大的原因**',
  `KITTI 張與張之間晃動 **±${KA.tsd.toFixed(2)}°**（動態），遠處仍差幾公尺`,
], {bullet: {indent: 18}}), M, TOP + 0.3, lw, 4.8, {fontSize: 19, paraSpaceAfter: 16});
box(s, [{t: '限制', o: {bold: true, fontSize: 18}},
  {t: `KITTI 只有 ${KA.n} 張，同一錄製日期、同一組 calib`, o: {bullet: true}},
  {t: '數值為程式自動偵測，尚未逐張人工確認', o: {bullet: true}},
  {t: '只量「靜態」角度；車身晃動、坡度要另外估', o: {bullet: true}},
  {t: '12.88 m 是舊的歷史預測，設定沒對齊，需重新推論', o: {bullet: true}}],
  M + lw + 0.4, TOP + 0.3, CW - lw - 0.4, 4.2, {fontSize: 16, paraSpaceAfter: 10});

// 14 下一步
s = slide('下一步',
  '接下來照郭老師的判斷，不再花時間在固定角度上，改查別的原因。' +
  '第一個是用同樣的設定重新跑 KITTI，這個跟張英超老師的國科會計畫書表 14 也是同一件事，程式已經準備好了。' +
  '第二個是 KITTI 張跟張之間的晃動，可以接俊祥的車道線坡度方法，一張一張估角度，再接到 GEMO3D。' +
  '第三個是把這 13 張人工確認完，然後再多加一些 KITTI 其他天的影像。');
bullets(s, [
  '用同樣設定重新跑 KITTI（同時補國科會計畫書表 14），查誤差真正來源',
  '動態俯仰：接俊祥的車道線坡度方法逐張估角度，再接 GEMO3D',
  'KITTI 13 張人工確認，並加入其他錄製日期的影像',
], M + 0.3, TOP + 0.3, CW - 0.6, 4.8);

fs.writeFileSync(path.join(DIR, '講稿.md'), '# 1206 進度報告 講稿\n\n數字為自動偵測、KITTI 尚未逐張人工確認；確認後更新 CSV 並重跑 build_report.cjs 會同步更新。\n\n' +
  SCRIPT.map(([t, n], i) => `## 第 ${i + 1} 頁　${t}\n\n${n}\n`).join('\n'));
// pptxgenjs 在同一段落的每個片段都寫一次 <a:pPr>，後面的會蓋掉項目符號；只保留每段第一個
const OUTF = path.join(DIR, 'GEMO3D_1206_地平線報告.pptx');
pres.write({outputType: 'nodebuffer'}).then(async buf => {
  const JSZip = require('jszip');
  const zip = await JSZip.loadAsync(buf);
  const PPR = /<a:pPr\b[^>]*\/>|<a:pPr\b[^>]*>.*?<\/a:pPr>/g;
  for (const name of Object.keys(zip.files).filter(n => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
    const xml = await zip.file(name).async('string');
    zip.file(name, xml.replace(/<a:p>.*?<\/a:p>/gs, para => { let first = true; return para.replace(PPR, m => first ? (first = false, m) : ''); }));
  }
  fs.writeFileSync(OUTF, await zip.generateAsync({type: 'nodebuffer', compression: 'DEFLATE'}));
  console.log('wrote', OUTF);
});
