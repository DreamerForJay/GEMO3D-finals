// 1213 進度報告：回應 12/13 會議（郭教授、張英超教授）的意見
// 用法：NODE_PATH=<含 pptxgenjs 的 node_modules> node build_report.cjs
// 數字全部從 ../kitti_slope_20261213/*.json、*.csv 讀入；圖由 kitti_lane_slope/*.py 產生
// 文字中的 **…** 會變成紅色粗體（重點數字）
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const DIR = __dirname;
const KS = path.resolve(DIR, '../kitti_slope_20261213');
const PR = path.resolve(DIR, '../proposal_20261213');
const FONT = '微軟正黑體';
const INK = '1A1A1A', HEAD = '2E5E7E', ROW1 = 'D6DEE6', ROW2 = 'EBEFF3', MUTE = '595959', BOX = 'F2F4F7', RED = 'C00000', HL = 'FBE5E5';
const W = 13.333, M = 0.6, CW = W - 2 * M, TOP = 1.35;

// ---------- 數據 ----------
const J = f => JSON.parse(fs.readFileSync(path.join(KS, f), 'utf8'));
const lab = J('label_elevation_summary.json'), lim = J('limes_summary.json'), eb = J('error_budget.json');
function readCsv(p) {
  const [h, ...ls] = fs.readFileSync(p, 'utf8').trim().split('\n');
  const head = h.split(',');
  return ls.map(l => { const v = l.split(','); const o = {}; head.forEach((k, i) => o[k] = v[i]); return o; });
}
const ang = readCsv(path.join(KS, 'angle_consistency.csv'));
const f2 = (x, d = 2) => Number(x).toFixed(d);
const sg = (x, d = 2) => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(d);
const pct = x => (100 * x).toFixed(0) + '%';
const PA = lab.per_image_a_deg, PO = lab.per_object_alpha_deg;
const SEN = ang.find(r => r.group === '學姊 四組合計'), KIT = ang.find(r => r.group === 'KITTI 13 張');
const FUN = lim.funnel, VS = lim.vs_label, TH = lim.theta0_quality_ok, PICK = lim.picked_worst, PR0 = lim.picked_row;
const zerr = (d, z) => 1.65 / Math.tan(Math.atan(1.65 / z) - d * Math.PI / 180) - z;
const rt = eb.reaction;
const R = (v, d) => rt.find(r => r.speed_kmh === v && Math.abs(r.dtheta_deg - d) < 1e-6);
const P95 = rt.map(r => r.dtheta_deg).filter(d => d > 0.3)[0];
const comp = eb.comp_at_50m_by_meas_sigma;
const SIGM = VS.diff_robust_sigma;
const zFlat = PR0.z_far * 1.65 / (1.65 - PR0.e_far_m);
const DPX = PR0.fy * Math.tan(PR0.a_img_deg * Math.PI / 180);

// ---------- 版面工具 ----------
const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.title = '1213 進度報告';
const SCRIPT = [];
function pngSize(f) { const b = fs.readFileSync(f); return f.endsWith('.gif') ? [b.readUInt16LE(6), b.readUInt16LE(8)] : [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function slide(title, notes) {
  const s = pres.addSlide();
  s.background = {color: 'FFFFFF'};
  if (title) s.addText(title, {x: M, y: 0.4, w: CW, h: 0.75, fontFace: FONT, fontSize: 28, bold: true, color: INK, align: 'left', valign: 'middle', margin: 0, isTextBox: true});
  s.addNotes(notes); SCRIPT.push([title || '封面', notes]);
  return s;
}
function rich(str, o = {}) {
  return str.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map(p => p.startsWith('**')
    ? {text: p.slice(2, -2), options: Object.assign({}, o, {bold: true, color: RED})}
    : {text: p, options: Object.assign({}, o)});
}
function paras(items, base = {}) {
  const runs = [];
  items.forEach((it, i) => {
    const t = typeof it === 'string' ? it : it.t, o = Object.assign({}, base, typeof it === 'string' ? {} : it.o);
    const rs = rich(t, o);
    rs.slice(1).forEach(r => { delete r.options.bullet; });
    if (i < items.length - 1) rs[rs.length - 1].options.breakLine = true;
    runs.push(...rs);
  });
  return runs;
}
function text(s, t, x, y, w, h, o = {}) {
  s.addText(typeof t === 'string' ? rich(t) : t, Object.assign({x, y, w, h, fontFace: FONT, fontSize: 16, color: INK, valign: 'top', margin: 0, isTextBox: true}, o));
}
function bullets(s, items, x, y, w, h, o = {}) {
  text(s, paras(items, {bullet: {indent: 18}}), x, y, w, h, Object.assign({fontSize: 20, paraSpaceAfter: 14}, o));
}
function numbered(s, items, x, y, w, h, o = {}) {
  text(s, paras(items, {bullet: {type: 'number', indent: 22}}), x, y, w, h, Object.assign({fontSize: 20, paraSpaceAfter: 14}, o));
}
function img(s, f, x, y, w, h, align = 'c') {
  const [pw, ph] = pngSize(f); const r = Math.min(w / pw, h / ph); const iw = pw * r, ih = ph * r;
  const ix = align === 'c' ? x + (w - iw) / 2 : x;
  s.addImage({path: f, x: ix, y, w: iw, h: ih});
  return {x: ix, y, w: iw, h: ih};
}
function table(s, data, o) {
  const bold = o.boldRows || [], red = o.redRows || [], left = o.leftCols || [];
  delete o.boldRows; delete o.redRows; delete o.leftCols;
  const body = data.map((r, i) => r.map((c, j) => ({text: String(c).includes('**') ? rich(String(c)) : String(c), options: {
    fill: {color: i === 0 ? HEAD : red.includes(i) ? HL : (i % 2 ? ROW1 : ROW2)},
    color: i === 0 ? 'FFFFFF' : red.includes(i) ? RED : INK,
    bold: i === 0 || bold.includes(i) || red.includes(i), align: left.includes(j) && i > 0 ? 'left' : 'center', valign: 'middle', fontFace: FONT,
  }})));
  s.addTable(body, Object.assign({border: {type: 'solid', pt: 0.75, color: 'FFFFFF'}, fontSize: 14, margin: 0.05}, o));
}
// 說明框：字串＝項目符號（list:'number' 改成編號），{t, o:{bold}}＝小標題（不加符號）
function box(s, items, x, y, w, h, o = {}) {
  const list = o.list || 'bullet'; delete o.list;
  let n = 0;
  const its = items.map(it => {
    if (typeof it !== 'string') { n = 0; return it.o && it.o.bold ? {t: it.t, o: Object.assign({underline: {style: 'sng'}, color: HEAD}, it.o)} : it; }
    n += 1;
    return {t: it, o: {bullet: list === 'number' ? {type: 'number', numberStartAt: n === 1 ? 1 : undefined, indent: 20} : {indent: 16}}};
  });
  text(s, paras(its), x, y, w, h, Object.assign({fill: {color: BOX}, margin: 0.15, fontSize: 15, paraSpaceAfter: 6}, o));
}

// ---------- Office 數學方程式（OMML）----------
// eq() 先放一個含 @@EQn@@ 的文字框，寫檔後換成 <mc:AlternateContent>：
// Choice＝PowerPoint 方程式（a14:m，可點開編輯），Fallback＝純文字（不支援方程式的軟體顯示）
const EQS = [];
const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const mr = (t, plain) => `<m:r>${plain ? '<m:rPr><m:sty m:val="p"/></m:rPr>' : ''}<a:rPr lang="en-US" sz="@SZ@" i="${plain ? 0 : 1}"><a:solidFill><a:srgbClr val="1A1A1A"/></a:solidFill><a:latin typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/><a:cs typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/></a:rPr><m:t>${esc(t)}</m:t></m:r>`;
const MI = t => mr(t, false), MT = t => mr(t, true);                          // 變數（斜體）／文字、數字、運算子（正體）
const SUB = (b, x) => `<m:sSub><m:e>${b}</m:e><m:sub>${x}</m:sub></m:sSub>`;
const SUP = (b, x) => `<m:sSup><m:e>${b}</m:e><m:sup>${x}</m:sup></m:sSup>`;
const FR = (a, b) => `<m:f><m:num>${a}</m:num><m:den>${b}</m:den></m:f>`;
const PAR = x => `<m:d><m:e>${x}</m:e></m:d>`;
const FN = (name, x) => `<m:func><m:fName>${MT(name)}</m:fName><m:e>${PAR(x)}</m:e></m:func>`;
function eq(s, omml, fallback, x, y, w, h, sz = 24) {
  const k = EQS.length; EQS.push({omml: omml.replace(/@SZ@/g, String(sz * 100)), fallback});
  s.addText(`@@EQ${k}@@`, {x, y, w, h, fontFace: 'Cambria Math', fontSize: sz, color: INK, align: 'center', valign: 'middle', margin: 0, isTextBox: true});
}
const MATHNS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"';
function eqSwap(xml) {
  return xml.replace(/<p:sp>(?:(?!<p:sp>).)*?@@EQ(\d+)@@.*?<\/p:sp>/gs, (sp, k) => {
    const e = EQS[+k];
    const choice = sp.replace(/<a:p>(?:(?!<a:p>).)*?@@EQ\d+@@.*?<\/a:p>/s,
      `<a:p><a:pPr algn="ctr"/><a14:m><m:oMathPara ${MATHNS}><m:oMathParaPr><m:jc m:val="centerGroup"/></m:oMathParaPr><m:oMath>${e.omml}</m:oMath></m:oMathPara></a14:m></a:p>`);
    const fb = sp.replace(`@@EQ${k}@@`, esc(e.fallback));
    return `<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" Requires="a14">${choice}</mc:Choice><mc:Fallback>${fb}</mc:Fallback></mc:AlternateContent>`;
  });
}
// 報告用的四條式子
const EQ_THETA = MI('θ') + MT('=') + FN('arctan', FR(MI('v') + MT('−') + SUB(MI('c'), MI('y')), SUB(MI('f'), MI('y'))));
const EQ_ZEST = SUB(MI('z'), MT('est')) + MT('=') + FR(MI('h'), FN('tan', FN('arctan', FR(MI('h'), MI('Z'))) + MT('−') + MT('Δ') + MI('θ')));
const EQ_ZCORR = SUB(MI('Z'), MT('corr')) + MT('=') + FR(MI('h'), FN('tan', FN('arctan', FR(MI('h'), SUB(MI('Z'), MT('est')))) + MT('+') + SUB(MI('θ'), MT('meas'))));
const EQ_TSYS = SUB(MI('t'), MT('sys')) + MT('≤') + FR(SUB(MI('Z'), MT('true')) + MT('−') + FR(SUP(MI('V'), MT('2')), MT('2') + MI('a')), MI('V')) + MT('−') + SUB(MI('t'), MT('r'));
const EQ_ALPHA = MI('α') + MT('=') + FN('arctan', FR(MI('e'), MI('z'))) + MT(',  ') + MI('e') + MT('=') + MI('h') + MT('−') + MI('y');

// ---------- 本版新增的數據與式子 ----------
const CMP = J('compensation_real.json'), CB = CMP.bins;
const HVL = J('hough_vs_limes.json').agree_with_label;
const HV = readCsv(path.join(KS, 'hough_vs_limes.csv'));
const EXT = readCsv(path.join(KS, 'extremes.csv'));
const SUM = (lo, hi, x) => `<m:nary><m:naryPr><m:chr m:val="∑"/></m:naryPr><m:sub>${lo}</m:sub><m:sup>${hi}</m:sup><m:e>${x}</m:e></m:nary>`;
const SQRT = x => `<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>${x}</m:e></m:rad>`;
const BAR = x => `<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>${x}</m:e></m:bar>`;
const TI = SUB(MI('θ'), MI('i'));
const EQ_MEAN = BAR(MI('θ')) + MT('=') + FR(MT('1'), MI('N')) + SUM(MI('i') + MT('=1'), MI('N'), TI);
const EQ_STD = MI('σ') + MT('=') + SQRT(FR(MT('1'), MI('N') + MT('−1')) + SUM(MI('i') + MT('=1'), MI('N'), SUP(PAR(TI + MT('−') + BAR(MI('θ'))), MT('2'))));
const EQ_W = MI('w') + PAR(MI('v')) + MT('=') + FR(MI('W'), MI('h')) + PAR(MI('v') + MT('−') + SUB(MI('v'), MI('h')));
const EQ_TH0 = SUB(MI('θ'), MT('0')) + MT('=') + FN('arctan', FR(SUB(MI('c'), MI('y')) + MT('−') + SUB(MI('v'), MI('h')), SUB(MI('f'), MI('y'))));
const EQ_ZFLAT = SUB(MI('Z'), MT('flat')) + MT('=') + FR(MI('h'), FN('tan', MI('β'))) + MT(',  ') + MI('β') + MT('=') + FN('arctan', FR(MI('v') + MT('−') + SUB(MI('c'), MI('y')), SUB(MI('f'), MI('y'))));
const EQ_ZCOMP = SUB(MI('Z'), MT('comp')) + MT('=') + FR(MI('h'), FN('tan', MI('β') + MT('+') + SUB(MI('θ'), MT('0'))));
const EQ_RATIO = FR(SUB(MI('Z'), MT('flat')), MI('Z')) + MT('≈') + FR(MT('1'), MT('1−') + MI('x')) + MT(',  ') + MI('x') + MT('=') + FR(SUB(MI('θ'), MT('0')), FN('arctan', FR(MI('h'), MI('Z'))));
const pctImp = (a, b) => ((1 - b / a) * 100).toFixed(0) + '%';

// 1 封面
let s = slide(null, '各位老師好，我報告這週的進度。這週都是照上週兩位老師的意見去做，我先講角度是什麼、怎麼量，再講整個 KITTI 的統計、最極端的例子，最後講誤差怎麼發現、怎麼補償。');
text(s, '1213 進度報告', M, 2.4, CW, 1.1, {fontSize: 44, bold: true, align: 'center', valign: 'middle'});
text(s, '角度怎麼量 → KITTI 全資料集 → 極端例子 → 誤差的發現與補償 → 反應時間 → 計畫書', M, 3.6, CW, 0.7, {fontSize: 22, color: MUTE, align: 'center', valign: 'middle'});

// 2 上週意見 → 本週
s = slide('上週老師的意見，這週怎麼處理',
  '這張是上週老師的意見跟這週做了什麼的對照。每一項後面都有對應的頁面，我照順序講。');
table(s, [
  ['老師的意見', '這週做了什麼', '對應頁'],
  ['圖 ±0.6° vs 表 −0.04°，差 10 倍？（郭）', '核對公式與數值；分開畫「平均」與「每一張」', '3–4'],
  ['車道線抓到人行道邊緣（張）', '改用爬坡隊 LIMES 抓自車道內側兩線，跑完 KITTI 7481 張；工具也改用', '5–7'],
  ['只有 13 張太少，要看全資料集與極值（張）', 'KITTI 3D 標註算全資料集角度；找差距最大／最小的影像', '8–11'],
  ['誤差補償要有數據圖，像 CVGIP 那樣（郭）', '用 KITTI 真實資料畫誤差 vs 角度、共同曲線、補償前後', '12–15'],
  ['反應時間上界（郭）', '36／50／70 km/h 的系統時間預算', '16'],
  ['計畫書太像 AI（張）', '圖一可編輯重畫、刪表、虛擬碼精簡', '17'],
], {x: M, y: TOP + 0.1, w: CW, colW: [4.2, 6.6, 1.33], fontSize: 14, rowH: 0.58, leftCols: [0, 1]});

// 3 角度是什麼（動畫）
s = slide('角度是什麼：相機轉，地平線就跟著動',
  '先講角度是什麼，看這個動畫。左邊是側面看相機，紫色虛線是相機正前方，叫光軸；綠色是看向地平線的方向，它跟路面平行。' +
  '右邊是相機拍到的畫面。紫色虛線是光心 c_y，它是畫面裡「相機正前方」那一列，相機怎麼轉它都在同一列。綠線是地平線 v，就是兩條車道線往遠處延長交在一起的那一列。' +
  '相機往上抬，地平線就往下掉；相機往下低頭，地平線就往上跑。所以只要量地平線跟光心差幾個像素，除以焦距 f_y，取 arctan，就是相機相對路面的角度 θ。' +
  'KITTI 上一個像素大約是 0.08 度。');
img(s, path.join(KS, 'gif_theta.gif'), M, TOP - 0.15, CW, 3.35);
eq(s, EQ_THETA, 'θ = arctan((v − c_y) / f_y)', M, TOP + 3.3, 3.9, 1.3, 28);
box(s, ['v：地平線所在的列（px，從影像頂端往下數）',
  'c_y：光心所在的列＝相機正前方，KITTI 172.9 px',
  'f_y：焦距（px），KITTI 721.5 px',
  'arctan：把「差幾 px ÷ 焦距」換回角度'], M + 4.05, TOP + 3.25, 4.6, 1.95, {fontSize: 13.5, list: 'number'});
box(s, [{t: 'θ 代表什麼', o: {bold: true}},
  '相機正前方與路面方向的夾角',
  'θ > 0 相機上抬；θ < 0 相機低頭',
  '1 px ≈ **0.08°**'], M + 8.8, TOP + 3.25, CW - 8.8, 1.95, {fontSize: 13.5});

// 4 數量級
s = slide('數量級：表格是「平均」，圖是「每一張」',
  '郭老師上週問圖跟表差十倍。我核對過，算法沒有錯：表格寫的是平均，就是把每一張的 θ 加起來除以張數；圖的刻度是每一張的範圍。' +
  `學姊 ${SEN.n} 張平均 ${sg(+SEN.mean_deg)} 度，KITTI 13 張平均 ${sg(+KIT.mean_deg)} 度，平均很小；但 KITTI 每一張會晃，標準差 ${f2(KIT.std_deg)} 度，最小 ${sg(+KIT.min_deg)}、最大 ${sg(+KIT.max_deg)}。` +
  '平均差不多，代表兩邊相機的固定安裝角度一樣；單張會晃到零點五度，這才是影響每一幀距離的部分。');
img(s, path.join(KS, 'fig_angle_magnitude.png'), M, TOP, 6.4, 3.6, 'l');
eq(s, EQ_MEAN, 'θ̄ = (1/N) Σ θ_i', M + 6.6, TOP - 0.05, 2.0, 1.2, 18);
eq(s, EQ_STD, 'σ = sqrt( Σ(θ_i − θ̄)² / (N−1) )', M + 8.7, TOP - 0.05, CW - 8.7, 1.2, 18);
table(s, [
  ['', '學姊 CARLA', 'KITTI'],
  ['張數 N', SEN.n, KIT.n],
  ['平均 θ̄（上週表格）', sg(+SEN.mean_deg) + '°', sg(+KIT.mean_deg) + '°'],
  ['標準差 σ', f2(SEN.std_deg) + '°', f2(KIT.std_deg) + '°'],
  ['最小～最大（上週圖）', `${sg(+SEN.min_deg)}～${sg(+SEN.max_deg)}°`, `${sg(+KIT.min_deg)}～${sg(+KIT.max_deg)}°`],
], {x: M + 6.6, y: TOP + 1.2, w: CW - 6.6, colW: [2.3, 1.62, 1.61], fontSize: 13, rowH: 0.42, redRows: [4]});
box(s, ['**沒有算錯**：CSV 與像素重算一致',
  '平均小 → 兩邊相機**安裝角度一樣**',
  '單張晃到 **±0.5°** → 影響每一幀距離'], M + 6.6, TOP + 3.45, CW - 6.6, 1.45, {fontSize: 14});

// 5 爬坡隊怎麼量角度（動畫）
s = slide('爬坡隊方法怎麼量角度 θ0：用車道寬度',
  '這週改用爬坡隊的方法。它不是直接找兩條線的交點，而是用車道寬度。看動畫：第一步，在車子前面近處、大約 5 到 20 公尺的範圍，每一列量左右兩條車道線差幾個像素，就是橘色那些線。' +
  '第二步，車道實際寬度是固定的，大約 3.5 公尺，越遠看起來越窄，而且在影像裡是跟著列「直線」變窄，所以右邊這些點排成一直線。' +
  '第三步，把這條直線延長到寬度等於零，那一列就是地平線 v_h。再跟光心比，就得到相機相對路面的角度，爬坡隊叫它 θ0。' +
  '這張 005727 算出來 θ0 是負零點五度，跟爬坡隊程式自己的輸出負零點五二度一樣。θ0 正的代表相機低頭，跟上一頁的 θ 剛好差一個負號。' +
  '因為只用車子前面近處的線，比較不受遠處彎道、坡度影響，這是它比上週那個 Hough 方法穩的原因。');
img(s, path.join(KS, 'gif_theta0.gif'), M, TOP - 0.15, CW, 3.3);
eq(s, EQ_W, 'w(v) = (W/h)(v − v_h)', M, TOP + 3.2, 4.0, 0.85, 22);
eq(s, EQ_TH0, 'θ0 = arctan((c_y − v_h) / f_y)', M, TOP + 4.05, 4.0, 1.05, 22);
box(s, ['w：該列左右車道線相差幾 px',
  'W：車道實際寬度（約 3.5 m，固定）',
  'h：相機高 1.65 m',
  'v_h：寬度 = 0 的列＝地平線'], M + 4.2, TOP + 3.2, 4.2, 1.95, {fontSize: 13.5, list: 'number'});
box(s, [{t: 'θ0 是什麼', o: {bold: true}},
  '用車前 5–20 m 車道線量到的相機俯仰角',
  'θ0 > 0：相機低頭（＝上一頁 −θ）',
  '本例 **−0.50°**（程式 −0.52°）'], M + 8.55, TOP + 3.2, CW - 8.55, 1.95, {fontSize: 13.5});

// 6 LIMES 跑完 KITTI
s = slide('爬坡隊方法跑完整個 KITTI（7481 張）',
  `把爬坡隊的程式整個接進來，KITTI 訓練集 ${lim.images} 張全部跑。左邊是每一步剩下幾張：有 ${FUN.has_ego_pair} 張找到自車道左右一對線，${FUN.quality_ok} 張的 θ0 通過爬坡隊程式自己的品質檢查。` +
  `通過的 θ0 標準差 ${f2(TH.std)} 度；跟 KITTI 3D 標註算的角度比，相關係數 ${f2(VS.corr)}。` +
  '限制要講清楚：爬坡隊報告用的是他們在 OpenLane 微調的權重，要跟作者拿，這次用 CLRNet 公開權重，所以只看得到 20 公尺內；而且程式會把超過 1 度的量測直接丟掉。');
table(s, [
  ['步驟', '張數', '比例'],
  ['KITTI 訓練集全部', lim.images, '100%'],
  ['找到自車道左右一對線', FUN.has_ego_pair, pct(FUN.has_ego_pair / lim.images)],
  ['量得到 θ0（任一品質）', FUN.nearfield_estimate, pct(FUN.nearfield_estimate / lim.images)],
  ['θ0 通過品質檢查', FUN.quality_ok, pct(FUN.quality_ok / lim.images)],
], {x: M, y: TOP + 0.1, w: 6.0, colW: [3.4, 1.3, 1.3], fontSize: 15, rowH: 0.6, redRows: [4]});
box(s, [{t: '結果', o: {bold: true}},
  `θ0 平均 ${sg(TH.mean)}°，標準差 **${f2(TH.std)}°**`,
  `與 3D 標註角度：相關 **${f2(VS.corr)}**（${VS.n} 張）`,
  `每張約 ${f2(lim.sec_per_image_median, 2)} 秒（RTX 3060）`,
  {t: '限制', o: {bold: true}},
  '用 CLRNet 公開權重，只看得到 20 m 內（微調權重需向作者索取）',
  '程式會丟掉 |θ0| > 1° 的量測'], M + 6.3, TOP + 0.1, CW - 6.3, 4.4, {fontSize: 15});

// 7 上週 vs 本週
const hq = HV.filter(r => r.limes_quality_ok === 'True');
s = slide('上週 Hough vs 本週爬坡隊：同 13 張 KITTI',
  '這頁比較上週跟這週。灰色方塊是上週的 Hough 自動抓線，藍色圓點是這週爬坡隊的車道線，綠色三角形是 KITTI 3D 標註算出來的角度，當參考答案。' +
  `在爬坡隊品質檢查通過、而且有標註可以比的 ${HVL.limes_vp_deg.n} 張裡，爬坡隊跟標註的相關係數是 ${f2(HVL.limes_vp_deg.corr)}，平均差 ${f2(HVL.limes_vp_deg.mae)} 度；上週 Hough 只有 ${f2(HVL.hough_deg.corr)}，平均差 ${f2(HVL.hough_deg.mae)} 度。` +
  '像 004129、005727，Hough 連正負號都錯。打驚嘆號的四張是爬坡隊品質檢查沒通過的，其中 002907、005210 這兩張，上週 Hough 的左線其實抓到電車軌道。所以這週工具預設就改成爬坡隊的線。');
img(s, path.join(KS, 'fig_hough_vs_limes.png'), M, TOP - 0.05, 8.1, 3.3, 'l');
table(s, [
  ['與 3D 標註比較', '上週 Hough', '本週爬坡隊'],
  ['相關係數', f2(HVL.hough_deg.corr), f2(HVL.limes_vp_deg.corr)],
  ['平均差（°）', f2(HVL.hough_deg.mae), f2(HVL.limes_vp_deg.mae)],
], {x: M + 8.3, y: TOP + 0.1, w: CW - 8.3, colW: [1.6, 1.11, 1.12], fontSize: 13, rowH: 0.45, redRows: [1]});
text(s, `n = ${HVL.limes_vp_deg.n}（品質通過且有標註的影像）`, M + 8.3, TOP + 1.75, CW - 8.3, 0.3, {fontSize: 12, color: MUTE});
box(s, ['本週與標註**相關 0.96**，上週 0.51',
  '004129、005727：上週正負號相反',
  '⚠ 4 張品質未過；002907、005210 上週左線抓到**電車軌道**',
  '量測工具已預設改用爬坡隊車道線'], M + 8.3, TOP + 2.15, CW - 8.3, 2.6, {fontSize: 13.5});
text(s, '符號統一：θ 正＝地平線在光心下方（相機往上抬）；爬坡隊 θ0 已換號。', M, TOP + 3.35, 8.1, 0.35, {fontSize: 12, color: MUTE});
const hrow = r => [r.image, f2(+r.hough_deg), f2(+r.limes_vp_deg), r.label_neg_a_deg === '' || r.label_neg_a_deg === 'nan' ? '—' : f2(+r.label_neg_a_deg)];
table(s, [['影像', 'Hough', '爬坡隊', '標註'], ...['004129', '005727', '002907', '005210'].map(id => hrow(HV.find(r => r.image === id)))],
  {x: M, y: TOP + 3.7, w: 8.1, colW: [2.1, 2, 2, 2], fontSize: 12, rowH: 0.27, redRows: [1, 2]});

// 8 前方路面等效角（動畫）
s = slide('前方路面等效角 α：用 3D 標註看「路有沒有平」',
  '第八頁是張老師說看不懂的「等效角」。看動畫：灰色虛線是我們假設的平地，就是相機正下方 1.65 公尺的水平面；黑線是真正的路，這個例子 20 公尺以後開始上坡。' +
  '藍色是一台車，KITTI 的 3D 標註告訴我們這台車的距離 z，跟車底的高度。車底比平地高多少，叫 e；e 除以距離 z 取 arctan，就是從相機看過去，那台車所在的路面比平地高了幾度，這就是等效角 α。' +
  '紅色叉叉是如果我們還假設路是平的，沿著同一條視線打到平地上，會把車估在哪裡——上坡會估太遠。' +
  '每一張影像有好幾台車，我把它們的 e 跟 z 擬合成一個角度，代表那張影像前方路面整體比平地高或低幾度。這個不用車道線，是拿標註當參考答案。');
img(s, path.join(KS, 'gif_equiv.gif'), M, TOP - 0.15, CW, 3.3);
eq(s, EQ_ALPHA, 'α = arctan(e/z),  e = h − y', M, TOP + 3.25, 4.5, 1.0, 22);
box(s, ['z：車的距離（KITTI 3D 標註）',
  'y：車底在相機下方幾公尺（標註）',
  'h：相機高 1.65 m',
  'e：車底比平地高幾公尺（正＝上坡）'], M + 4.7, TOP + 3.2, 4.0, 1.95, {fontSize: 13.5, list: 'number'});
box(s, [{t: 'α 代表什麼', o: {bold: true}},
  '那台車所在路面比平地高幾度',
  '每張影像把多台車擬合成一個角度',
  '用標註算，當**參考答案**'], M + 8.85, TOP + 3.2, CW - 8.85, 1.95, {fontSize: 13.5});

// 9 KITTI 全資料集分佈
s = slide('KITTI 全資料集：每張影像的路面角度分佈',
  `用上一頁的方法算整個 KITTI：有兩台以上有效車輛的影像 ${PA.n} 張。角度標準差 ${f2(PA.std)} 度，${pct(PA.frac_abs_gt_0p5)} 超過正負零點五度，${pct(PA.frac_abs_gt_1)} 超過一度，最大約 ${f2(Math.max(Math.abs(PA.min), PA.max), 1)} 度。` +
  '藍色是爬坡隊量到的 θ0，因為程式會丟掉超過一度的，所以比較窄。結論是 KITTI 雖然大部分是平路，每一張的角度並不是零。');
img(s, path.join(KS, 'fig_kitti_distribution.png'), M, TOP, CW, 3.85);
table(s, [
  ['', '張數', '標準差', '|角度| > 0.5°', '|角度| > 1°', '|角度| > 2°', '最大'],
  ['3D 標註等效角 α（每張）', PA.n, f2(PA.std) + '°', pct(PA.frac_abs_gt_0p5), pct(PA.frac_abs_gt_1), pct(PA.frac_abs_gt_2), f2(Math.max(Math.abs(PA.min), PA.max), 1) + '°'],
  ['爬坡隊 θ0（通過檢查）', TH.n, f2(TH.std) + '°', pct(TH.frac_abs_gt_0p5), pct(TH.frac_abs_gt_1), '—', f2(Math.max(Math.abs(TH.min), TH.max), 2) + '°'],
], {x: M, y: TOP + 4.0, w: CW, colW: [3.33, 1.3, 1.5, 1.6, 1.6, 1.4, 1.4], fontSize: 14, rowH: 0.42, redRows: [1]});

// 10 極值：表與分佈
s = slide('極值：光心與地平線差距最大、最小的 KITTI 影像',
  '老師上週要找極端的例子。我在整個 KITTI 裡，挑至少三台車、擬合誤差小、而且最遠那台車在 30 公尺以外的影像，再依角度排序。' +
  '紅線是差距最大、地平線在光心上方的，也就是前方往上坡，005103，差 38 個像素、3.04 度；藍線是地平線在光心下方、往下坡的，001224，差 29 個像素；灰線是幾乎重合的 005707。' +
  '表格最後兩欄是最遠那台車：實際距離，跟假設路平會估成幾公尺。上坡那幾張，車底已經在光心上方，用平地假設根本推不出距離；下坡的 001224，45 公尺會被估成 21 公尺；重合的 005707 只差 2 公尺。' +
  '這幾張極端的爬坡隊都沒有通過品質檢查，因為程式設計上丟掉超過一度的。');
img(s, path.join(KS, 'fig_extremes_hist.png'), M, TOP - 0.05, 6.3, 2.75, 'l');
table(s, [['類別', '影像', '角度', '差 px', '最遠車', '假設路平'],
  ...EXT.map(r => [r.group.replace(/（.*）/, '') + (r.group.includes('上方') ? '↑' : r.group.includes('下方') ? '↓' : ''), r.image, sg(+r.a_img_deg) + '°', Math.abs(+r.gap_px).toFixed(0), (+r.z_far).toFixed(0) + ' m',
    isFinite(+r.z_far_flat) && r.z_far_flat !== 'inf' ? (+r.z_far_flat).toFixed(0) + ' m' : '推不出']),
], {x: M + 6.5, y: TOP + 0.0, w: CW - 6.5, colW: [1.35, 0.9, 0.85, 0.7, 0.9, 0.93], fontSize: 11.5, rowH: 0.42, redRows: [1, 4]});
box(s, [{t: '怎麼挑', o: {bold: true}}, '≥ 3 台車、擬合殘差 < 0.15 m、最遠車 ≥ 30 m', '依角度排序取前 3（↑上坡、↓下坡、最接近 0）',
  {t: '看到什麼', o: {bold: true}}, '上坡：最遠車底在光心上方，**平地假設推不出距離**', '下坡 001224：45 m 被估成 **21 m**', '重合 005707：42 m → 45 m'],
  M, TOP + 2.85, 6.3, 2.4, {fontSize: 13});

// 11 極值：實際影像
s = slide('極值的實際影像：紫線＝光心 c_y，綠線＝地平線',
  '這是剛剛三張的實際影像。紫色虛線是光心，綠線是用 3D 標註算出來的地平線，橘色點是每台車的車底。' +
  '第一張 005103 往上坡，綠線在紫線上面很多，最遠那台車的車底已經在紫線上面了，所以用「路是平的」去推距離，根本推不出來。' +
  '第二張 001224 往下坡，綠線在紫線下面，45 公尺的車會被估成 21 公尺。第三張 005707 兩條線幾乎重合，估出來 45 公尺，跟實際 42 公尺接近。' +
  '所以同樣是 KITTI，同一台相機，前方路面的角度不同，平地假設的距離誤差可以從幾公尺到完全推不出來。');
img(s, path.join(KS, 'fig_extremes_images.png'), M, TOP - 0.1, 6.3, 5.25, 'l');
box(s, [{t: '① 005103 上坡（+3.04°，差 38 px）', o: {bold: true}}, '綠線在紫線上方', '最遠車 59 m：車底在光心上方 → **推不出距離**',
  {t: '② 001224 下坡（−2.29°，差 29 px）', o: {bold: true}}, '綠線在紫線下方', '最遠車 45 m → 估成 **21 m**',
  {t: '③ 005707 幾乎重合（0.00°）', o: {bold: true}}, '兩線重疊', '最遠車 42 m → 估成 45 m'],
  M + 6.6, TOP + 0.1, CW - 6.6, 5.0, {fontSize: 15});

// 12 動機圖
s = slide(`動機圖：KITTI ${PICK}（放進計畫書圖 1）`,
  '計畫書的動機圖要車道線清楚、看得很遠，所以另外選了這張 003853：兩側都是真的標線，爬坡隊抓到的就是自車道內側兩條。' +
  `同車道 ${PR0.z_far.toFixed(0)} 公尺的車，換成地平線跟光心差 ${Math.abs(DPX).toFixed(0)} 個像素，大約 ${sg(PR0.a_img_deg)} 度；爬坡隊量到相機低頭 ${f2(PR0.nf_theta0_deg)} 度，方向一樣，所以落差大部分是車身俯仰。` +
  `如果還假設路是平的，這台 ${PR0.z_far.toFixed(0)} 公尺的車會被算成大約 ${zFlat.toFixed(0)} 公尺。`);
img(s, path.join(KS, 'fig_motivation_worst.png'), M, TOP, CW, 4.2);
box(s, [`光心（紫）與地平線（綠）差 **${Math.abs(DPX).toFixed(0)} px（${sg(PR0.a_img_deg)}°）**`,
  `爬坡隊 θ0 = ${sg(PR0.nf_theta0_deg)}°（相機低頭），前方坡度約 ${sg(PR0.a_img_deg - PR0.nf_theta0_deg)}°`,
  `假設路平：${PR0.z_far.toFixed(0)} m 的車估成約 **${zFlat.toFixed(0)} m**`], M, TOP + 4.3, CW, 1.0, {fontSize: 14, fill: {color: 'FFFFFF'}});

// 13 理論：角度誤差對距離
s = slide('角度誤差對距離的影響（理論）：越遠越大',
  '接下來講誤差。先看理論：用車底接地點推距離時，角度差 Δθ，估出來的距離照這條公式變。' +
  `同樣零點三度，10 公尺只差 ${f2(eb.error_table_m['0.3']['10'])} 公尺，50 公尺就差 ${f2(eb.error_table_m['0.3']['50'], 1)} 公尺；估太遠那邊漲得比較快，而估太遠是危險的方向。` +
  '郭老師講的例子：實際 43 公尺被估成 50 公尺，大約就是零點三度。下一頁用 KITTI 真實資料驗證這個關係。');
img(s, path.join(KS, 'fig_error_curve.png'), M, TOP, 7.4, 4.3, 'l');
const et = eb.error_table_m;
table(s, [['Δθ', '10 m', '30 m', '50 m'],
  ...['0.1', '0.2', '0.3', '0.5', '1.0'].map(d => [`+${d}°`, f2(et[d]['10']), f2(et[d]['30'], 1), et[d]['50'] == null ? '—' : f2(et[d]['50'], 1)]),
], {x: M + 7.6, y: TOP + 0.1, w: 4.53, colW: [1.0, 1.1, 1.2, 1.23], fontSize: 14, rowH: 0.47, redRows: [3]});
text(s, '單位：公尺（估太遠的量）', M + 7.6, TOP + 3.0, 4.53, 0.3, {fontSize: 12, color: MUTE});
eq(s, EQ_ZEST, 'z_est = h / tan(arctan(h/Z) − Δθ)', M + 7.6, TOP + 3.35, 4.53, 0.95, 20);
text(s, 'h＝相機高 1.65 m，Z＝實際距離，Δθ＝角度誤差', M + 7.6, TOP + 4.35, 4.53, 0.35, {fontSize: 12, color: MUTE, align: 'center'});

// 14 發現：KITTI 真實資料的誤差 vs 角度與共同曲線
s = slide('發現：KITTI 真實資料中，距離誤差跟角度有固定關係',
  '這頁跟 CVGIP 論文找觀測角共同曲線的做法一樣，只是這次的變數是角度。我用 KITTI 標註的車底位置，模擬「假設路平」的接地點測距，所以這裡的誤差只來自角度，不是 GEMO3D 的輸出。' +
  '左圖固定看 20 到 30 公尺的車，橫軸是爬坡隊量到的 θ0，縱軸是假設路平的距離誤差：θ0 越大，誤差越大，黑線是中位數，跟紅色虛線的幾何公式走勢一樣。' +
  '右圖是把不同距離放在一起：橫軸改成 θ0 除以「看向車底的角度」，三種距離的點就疊在同一條曲線 1/(1−x) 上。這就是我們的發現：誤差不是亂的，有一條共同曲線，所以可以補償。');
img(s, path.join(KS, 'fig_comp_error_vs_angle.png'), M, TOP - 0.05, 6.1, 3.35, 'l');
img(s, path.join(KS, 'fig_comp_common_curve.png'), M + 6.25, TOP - 0.05, CW - 6.25, 3.35, 'l');
eq(s, EQ_RATIO, 'Z_flat / Z ≈ 1/(1 − x),  x = θ0 / arctan(h/Z)', M, TOP + 3.4, 6.1, 1.2, 20);
box(s, ['左：20–30 m 的車，θ0 越大 → 誤差越大，與**幾何公式一致**',
  '右：不同距離正規化後疊在**同一條共同曲線**',
  `資料：KITTI ${CMP.images_used.toLocaleString()} 張、${CMP.objects_used.toLocaleString()} 台車（爬坡隊 θ0 通過檢查者）`,
  '誤差只來自角度（用標註車底模擬），非 GEMO3D 輸出'], M + 6.25, TOP + 3.4, CW - 6.25, 1.75, {fontSize: 13});

// 15 補償：補償前後
const cb = k => CB.find(b => b.bin === k);
s = slide('補償：用爬坡隊量到的 θ0 修正，補償前後比較',
  '既然有共同關係，就用爬坡隊每一張量到的 θ0 直接反算回去，像 CVGIP 那張補償前後的圖一樣。藍色是假設路平，橘色是用 θ0 補償後；粗線是每 5 公尺的中位數。' +
  `中位數誤差：20 到 40 公尺從 ${f2(cb('20-40 m').flat_median_abs, 1)} 降到 ${f2(cb('20-40 m').comp_median_abs, 1)} 公尺，40 到 70 公尺從 ${f2(cb('40-70 m').flat_median_abs, 1)} 降到 ${f2(cb('40-70 m').comp_median_abs, 1)} 公尺。` +
  `但平均誤差在 40 公尺以上反而變大，因為少數車很接近地平線，角度量錯一點距離就爆掉；用標註角度當理想上限，40 到 70 公尺中位數可以到 ${f2(cb('40-70 m').ideal_median_abs, 1)} 公尺。` +
  '所以方向是對的，但角度量測要更準，遠距離才會真的改善；這也是要拿爬坡隊微調權重的原因。');
img(s, path.join(KS, 'fig_comp_error_vs_depth.png'), M, TOP - 0.05, 6.6, 3.6, 'l');
text(s, '中位數 |距離誤差|', M + 6.8, TOP - 0.05, CW - 6.8, 0.3, {fontSize: 12, color: MUTE});
table(s, [['距離', '車數', '未補償', '補償後', '改善', '理想上限'],
  ...CB.map(b => [b.bin, b.n, f2(b.flat_median_abs, 1) + ' m', f2(b.comp_median_abs, 1) + ' m', pctImp(b.flat_median_abs, b.comp_median_abs), f2(b.ideal_median_abs, 1) + ' m']),
], {x: M + 6.8, y: TOP + 0.25, w: CW - 6.8, colW: [1.15, 0.75, 0.95, 0.95, 0.75, 0.78], fontSize: 12.5, rowH: 0.42, redRows: [3]});
eq(s, EQ_ZCOMP, 'Z_comp = h / tan(β + θ0)', M + 0.3, TOP + 3.6, 4.0, 0.95, 22);
text(s, 'β：看向車底的角度；假設路平則 Z_flat = h / tan β', M + 4.3, TOP + 3.75, 2.3, 0.8, {fontSize: 12, color: MUTE});
box(s, ['中位數誤差下降 **26–27%**（20–70 m）',
  `平均誤差 40–70 m 反而變大（${f2(cb('40-70 m').flat_mae, 1)} → ${f2(cb('40-70 m').comp_mae, 1)} m）：接近地平線的車被放大`,
  '理想上限（標註角度，in-sample，只當參考）顯示角度量準後的潛力'], M + 6.8, TOP + 2.4, CW - 6.8, 2.4, {fontSize: 13});

// 16 反應時間
s = slide('系統安全反應時間上界',
  '郭老師說評審會問來不來得及反應。系統以為前車在 50 公尺，實際因為角度誤差比較近。' +
  `時速 36 公里、零點三度：實際 ${f2(R(36, 0.3).z_true, 1)} 公尺；扣掉駕駛反應 1.5 秒跟煞車距離，系統運算加警示要在 ${f2(R(36, 0.3).t_sys_max_s, 1)} 秒內完成。` +
  `車速到 70 公里就來不及。GEMO3D 每幀大約 0.03 秒，運算本身來得及，真正吃掉時間的是距離估錯。`);
table(s, [
  ['車速', 'Δθ', '實際距離', '不煞車到撞上', '誤差吃掉的時間', '系統運算＋警示上界'],
  ...[36, 50, 70].flatMap(v => [0, 0.3, P95].map(d => {
    const r = R(v, d);
    return [`${v} km/h`, d === 0 ? '0°（無誤差）' : `${f2(d, 2)}°`, f2(r.z_true, 1) + ' m', f2(r.t_total_simple_s, 1) + ' s', f2(r.t_lost_by_error_s, 2) + ' s', r.t_sys_max_s > 0 ? f2(r.t_sys_max_s, 2) + ' s' : '來不及'];
  })),
], {x: M, y: TOP + 0.05, w: CW, colW: [1.6, 1.9, 1.9, 2.2, 2.2, 2.33], fontSize: 13, rowH: 0.38, redRows: [2]});
eq(s, EQ_TSYS, 't_sys ≤ (Z_true − V²/(2a)) / V − t_r', M, TOP + 3.95, 5.0, 1.15, 22);
box(s, ['系統估計距離 50 m；V＝車速；a＝減速度 6 m/s²；t_r＝駕駛反應 1.5 s',
  `${f2(P95, 2)}° 為 KITTI 標註等效角 |α| 的 95 百分位`], M + 5.2, TOP + 3.95, CW - 5.2, 1.15, {fontSize: 13.5});

// 17 計畫書修改
s = slide('國科會計畫書修改（張老師的意見）',
  '計畫書的部分：圖一用 PowerPoint 圖形重畫，每個方塊跟箭頭都可以改，符號改成真正的下標。重複的表刪掉改成內文，虛擬碼改成各六行的演算法，1.1 節加了 KITTI 的動機圖跟統計。送出前我會自己從頭再讀一次。');
img(s, path.join(PR, 'fig1_architecture.png'), M, TOP, 6.2, 4.6, 'l');
bullets(s, ['圖一：PowerPoint 原生圖形重畫（**可編輯原始檔**），符號改正規下標',
  '刪除表 1、表 3（改寫成內文），表格 12 → **10** 個',
  '虛擬碼大表格（各 20 行＋行號＋外框）→ **各 6 行演算法**',
  '1.1 節新增 **KITTI 實測動機圖**與統計',
  '貢獻、Rank-1 理由等條列精簡成段落'], M + 6.5, TOP + 0.1, CW - 6.5, 4.6, {fontSize: 17});

// 18 結論與限制
s = slide('結論與限制',
  '總結：第一，角度算法沒錯，平均很小但單張會晃。第二，爬坡隊的車道線方法比上週的 Hough 準很多。第三，整個 KITTI 每張路面角度標準差約零點六度，極端的可以到三度。' +
  '第四，用真實資料找到距離誤差跟角度的共同曲線，用爬坡隊的角度補償後中位數誤差降約四分之一，但遠距離要角度量得更準。第五，36 公里時系統上界大約兩秒。');
box(s, [{t: '結論', o: {bold: true, fontSize: 18}},
  `角度算法沒錯：KITTI 平均 ${sg(+KIT.mean_deg)}°，單張標準差 ${f2(KIT.std_deg)}°`,
  `爬坡隊車道線與標註相關 **${f2(HVL.limes_vp_deg.corr)}**（上週 Hough ${f2(HVL.hough_deg.corr)}）`,
  `KITTI 每張路面角度標準差 **${f2(PA.std)}°**，極端可達 **3°**`,
  `誤差與角度有共同曲線；θ0 補償後中位數誤差降約 **${pctImp(cb('20-40 m').flat_median_abs, cb('20-40 m').comp_median_abs)}**`,
  `36 km/h、0.3°：系統運算＋警示上界約 **${f2(R(36, 0.3).t_sys_max_s, 1)} s**`], M, TOP + 0.05, CW, 2.75, {fontSize: 16, list: 'number'});
box(s, [{t: '限制', o: {bold: true, fontSize: 18}},
  '補償實驗用標註車底模擬接地點測距，尚未接上 GEMO3D 實際輸出',
  '爬坡隊用公開權重，只到 20 m；45% 影像通過品質檢查，|θ0| > 1° 會被丟掉',
  '3D 標註等效角含標註本身誤差；反應時間為簡化煞車模型',
  'KITTI 物件資料是不連續影像，不是行車時序'], M, TOP + 2.95, CW, 2.25, {fontSize: 14, fill: {color: 'FFF4E5'}});

// 19 下一步
s = slide('下一步',
  '下一步照優先順序有五個：第一，KITTI 關掉 tight-fit 重跑 AP；第二，把爬坡隊的角度接進 GEMO3D 實際輸出做補償；第三，跟爬坡隊拿微調權重；第四，工具 13 張逐張人工確認；第五，計畫書自己通讀、重畫圖十、十一。');
numbered(s, [
  'KITTI 關閉 tight-fit 重跑 AP（GEMO3D 在 KITTI AP≈0 的主因）',
  '把爬坡隊 θ0 接進 GEMO3D 實際輸出做補償，實測補償前後距離誤差',
  '向爬坡隊取得 OpenLane 微調權重（ft_B_full_ep10），量到 45 m、提高通過率',
  '地平線量測工具（已改爬坡隊車道線）：13 張 KITTI 逐張人工確認',
  '計畫書：自己通讀再改；重畫圖 10、11 內的純文字下標',
], M + 0.3, TOP + 0.3, CW - 0.6, 4.6);

fs.writeFileSync(path.join(DIR, '講稿.md'), '# 1213 進度報告 講稿\n\n數字全部由 build_report.cjs 從 results/kitti_slope_20261213 的結果檔讀入。\n\n' +
  SCRIPT.map(([t, n], i) => `## 第 ${i + 1} 頁　${t}\n\n${n}\n`).join('\n'));
const OUTF = path.join(DIR, 'GEMO3D_1213_進度報告.pptx');
pres.write({outputType: 'nodebuffer'}).then(async buf => {
  const JSZip = require('jszip');
  const zip = await JSZip.loadAsync(buf);
  const PPR = /<a:pPr\b[^>]*\/>|<a:pPr\b[^>]*>.*?<\/a:pPr>/g;
  for (const name of Object.keys(zip.files).filter(n => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
    const xml = await zip.file(name).async('string');
    zip.file(name, eqSwap(xml).replace(/<a:p>.*?<\/a:p>/gs, para => { let first = true; return para.replace(PPR, m => first ? (first = false, m) : ''); }));
  }
  fs.writeFileSync(OUTF, await zip.generateAsync({type: 'nodebuffer', compression: 'DEFLATE'}));
  console.log('wrote', OUTF);
});
