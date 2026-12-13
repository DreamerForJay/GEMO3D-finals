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
function pngSize(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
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
    if (typeof it !== 'string') { n = 0; return it; }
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

// 1 封面
let s = slide(null, '各位老師好，我報告這週的進度。這週都是照上週日開會兩位老師的意見去做的，我一項一項對應著講。');
text(s, '1213 進度報告', M, 2.4, CW, 1.1, {fontSize: 44, bold: true, align: 'center', valign: 'middle'});
text(s, '回應上週會議：角度數量級、KITTI 全資料集坡度、誤差補償與反應時間、計畫書修改', M, 3.6, CW, 0.7, {fontSize: 22, color: MUTE, align: 'center', valign: 'middle'});

// 2 上週意見 → 本週
s = slide('上週老師的意見，這週怎麼處理',
  '上週老師給了五個意見，我整理成這張表。' +
  '第一個是郭老師問的，圖跟表的角度好像差了十倍。我核對過了，計算沒有錯，是圖在畫每一張、表在寫平均，等一下第三、四頁說明。' +
  '第二個是張老師說車道線抓到人行道邊緣，跟爬坡隊的邏輯不一樣。這週我把爬坡隊的程式整個接進來，用他們的方法重跑。' +
  `第三個是 13 張太少。這週把 KITTI 訓練集 ${lim.images} 張全部跑了，另外也用 KITTI 自己的 3D 標註算了整個資料集的坡度分佈。` +
  '第四個是郭老師建議的誤差補償跟反應時間上界，我把數字算出來了。第五個是計畫書，圖一重畫成可以編輯的檔案，虛擬碼跟表格都精簡了。');
table(s, [
  ['老師的意見', '這週做了什麼', '結果'],
  ['圖 ±0.6° vs 表 −0.04°，差 10 倍？（郭）', '同一份資料重算平均／標準差／最小／最大', `**沒有算錯**：表＝平均，圖的刻度＝每張的範圍`],
  ['車道線抓到人行道邊緣（張）', '接入爬坡隊 LIMES 程式，抓自車道最內側兩條線', `${lim.images} 張全跑；${FUN.has_ego_pair} 張有自車道線對`],
  ['只有 13 張太少（張）', 'KITTI 全訓練集統計＋找最壞情況', `等效角標準差 **${f2(PA.std)}°**，**${pct(PA.frac_abs_gt_1)}** 超過 ±1°`],
  ['誤差補償、反應時間上界（郭）', '誤差曲線反算補償；不同車速的時間預算', `36 km/h：系統須在 **${f2(R(36, 0.3).t_sys_max_s, 1)} 秒**內完成`],
  ['計畫書太像 AI（張）', '圖一重畫成可編輯檔、精簡表格與虛擬碼', '刪 2 個表、虛擬碼改成 6 行演算法'],
], {x: M, y: TOP + 0.1, w: CW, colW: [3.6, 4.6, 3.93], fontSize: 14, rowH: 0.62, leftCols: [0, 1, 2]});

// 3 角度怎麼算
s = slide('角度怎麼算：每個符號是什麼',
  '先把上週那條公式講清楚。θ 等於 arctan 括號 v 減 c_y 除以 f_y。' +
  'v 是地平線在影像裡的高度，單位是像素，從影像最上面往下數；地平線就是兩條車道線往遠處延長、交在一起的那個點，叫滅點，它所在的那一列。' +
  'c_y 是光心的高度，就是相機正前方、也就是光軸打到影像的那一列，KITTI 是 172.9 像素，這是相機出廠校正就給的。' +
  'f_y 是焦距，也是用像素當單位，KITTI 是 721.5 像素。v 減 c_y 是地平線比光心低多少像素，除以焦距就是對邊除以鄰邊，取 arctan 就換回角度。' +
  '所以這個角度的意思是：相機正前方，跟路面延伸到遠處的方向，兩者的夾角，也就是相機相對路面的俯仰角。正的代表地平線在光心下面，相機往上抬；負的代表相機往下低頭。' +
  '量級的感覺是：KITTI 上一個像素大約零點零八度。');
img(s, path.join(KS, 'fig_angle_symbols.png'), M, TOP - 0.1, CW, 3.05);
eq(s, EQ_THETA, 'θ = arctan((v − c_y) / f_y)', M, TOP + 3.05, 4.6, 1.15, 28);
box(s, ['v：地平線（滅點）所在的列，從影像頂端往下數的像素',
  'c_y：光心所在的列＝相機正前方（光軸）打到影像的位置，KITTI 172.9 px',
  'f_y：焦距，以像素為單位，KITTI 721.5 px',
  'arctan：把「對邊／鄰邊」的比例換回角度（度）'], M + 4.8, TOP + 3.0, 4.15, 2.15, {fontSize: 13.5, list: 'number'});
box(s, [{t: 'θ 代表什麼', o: {bold: true}},
  '相機光軸與「路面往遠處延伸方向」的夾角＝相機相對路面的俯仰角',
  'θ > 0：地平線在光心下方，相機往上抬；θ < 0：相機往下低頭',
  '1 px ≈ **0.08°**'], M + 9.1, TOP + 3.0, CW - 9.1, 2.15, {fontSize: 13.5});

// 4 數量級
s = slide('數量級：表格是「平均」，圖是「每一張」',
  '再回答郭老師的問題。上週那張圖右邊的刻度是負零點六到正零點六，表格寫負零點零四、零點零二，看起來差十倍。' +
  '我把資料重新核對，CSV 裡的角度跟從像素重算的完全一樣，沒有弧度跟度混用。' +
  `差別是：表格寫的是平均，就是圖上黑色那條橫線，學姊 ${SEN.n} 張平均 ${sg(+SEN.mean_deg)} 度，KITTI 13 張平均 ${sg(+KIT.mean_deg)} 度；圖的刻度是為了把每一張的點都畫進去。` +
  `KITTI 每一張其實會晃，標準差 ${f2(KIT.std_deg)} 度，最小 ${sg(+KIT.min_deg)}、最大 ${sg(+KIT.max_deg)}。` +
  '所以兩個數字都對，但意義不一樣：平均差不多，代表兩邊相機的固定安裝角度一樣；單張會晃到零點五度，這個才是影響每一幀距離的部分。');
img(s, path.join(KS, 'fig_angle_magnitude.png'), M, TOP, 7.3, 4.1, 'l');
table(s, [
  ['', '學姊 CARLA', 'KITTI'],
  ['張數', SEN.n, KIT.n],
  ['平均（上週表格）', sg(+SEN.mean_deg) + '°', sg(+KIT.mean_deg) + '°'],
  ['標準差', f2(SEN.std_deg) + '°', f2(KIT.std_deg) + '°'],
  ['最小～最大（上週圖）', `${sg(+SEN.min_deg)}～${sg(+SEN.max_deg)}°`, `${sg(+KIT.min_deg)}～${sg(+KIT.max_deg)}°`],
], {x: M + 7.55, y: TOP + 0.1, w: 4.58, colW: [1.8, 1.39, 1.39], fontSize: 13, rowH: 0.45, redRows: [4]});
box(s, ['**沒有算錯**：CSV 與像素重算一致，沒有弧度／度混用',
  '平均差不多 → 兩邊相機的**固定安裝角度一樣**',
  '單張會晃到 **±0.5°** → 這才是影響每一幀距離的部分',
  '上週問題在呈現：圖沒標平均；新圖直接標出'], M + 7.55, TOP + 2.55, 4.58, 2.3, {fontSize: 14});

// 4 爬坡隊車道線
s = slide('改用爬坡隊的車道線方法（LIMES），跑完整個 KITTI',
  '第二個是車道線。張老師說得對，上週那個自動抓線的小程式會抓到最外側的路緣，跟爬坡隊抓自車道最內側兩條線不一樣。' +
  '這週我直接把爬坡隊 GitHub 上的程式接進來，用他們挑自車道線、檢查車道寬的那套邏輯，不是自己再寫一套。KITTI 的主點不在影像中間，我先把影像平移到中間再丟進去，相機高用 KITTI 的 1.65 公尺。' +
  `${lim.images} 張裡面，有 ${FUN.has_ego_pair} 張找到自車道左右一對線，其中 ${FUN.quality_ok} 張近場量測通過品質檢查，可以算出相機相對路面的俯仰 θ0。` +
  `θ0 跟 KITTI 3D 標註算出來的角度，相關係數 ${f2(VS.corr)}，差的標準差大約 ${f2(SIGM)} 度。` +
  '限制要講清楚：爬坡隊報告裡的成績是用他們自己在 OpenLane 微調的權重，那個要跟作者拿，我這次用的是 CLRNet 公開的 CULane 權重，所以只能量到 20 公尺內；而且他們的程式設計上會把超過 1 度的近場量測直接丟掉，所以 θ0 的分佈最多只到正負 1 度。');
table(s, [
  ['步驟', '張數', '比例'],
  ['KITTI 訓練集全部', lim.images, '100%'],
  ['找到自車道左右一對線', FUN.has_ego_pair, pct(FUN.has_ego_pair / lim.images)],
  ['近場量到 θ0（任一品質）', FUN.nearfield_estimate, pct(FUN.nearfield_estimate / lim.images)],
  ['θ0 通過品質檢查', FUN.quality_ok, pct(FUN.quality_ok / lim.images)],
  ['輸出前方坡度剖面', FUN.profile_output, pct(FUN.profile_output / lim.images)],
], {x: M, y: TOP + 0.1, w: 6.0, colW: [3.4, 1.3, 1.3], fontSize: 15, rowH: 0.55, redRows: [4]});
box(s, [{t: 'θ0 統計（通過檢查者）', o: {bold: true}},
  `平均 ${sg(TH.mean)}°，標準差 **${f2(TH.std)}°**`,
  `與 3D 標註等效角：相關 **${f2(VS.corr)}**，差的穩健標準差 ${f2(SIGM)}°（n=${VS.n}）`,
  {t: ' ', o: {fontSize: 8}},
  {t: '限制', o: {bold: true}},
  '用 CLRNet 公開 CULane 權重（爬坡隊微調權重需向作者索取），只輸出到 20 m',
  'LIMES 會拒絕 |θ0| > 1° 的近場量測，因此 θ0 分佈被截在 ±1°',
  `每張約 ${f2(lim.sec_per_image_median, 2)} 秒（RTX 3060）`], M + 6.3, TOP + 0.1, CW - 6.3, 4.6, {fontSize: 15});

// 5 KITTI 全資料集分佈
s = slide('KITTI 全資料集：前方路面角度分佈',
  '第三個是張老師說 13 張太少。我用兩種方法看整個 KITTI。綠色是用 KITTI 自己的 3D 標註：每台車的車底位置，比相機正下方的水平面高或低多少，除以距離，就是那台車所在路面相對相機的角度，這個不靠車道線，是標註的真值。' +
  `有兩台以上有效車輛的影像有 ${PA.n} 張，角度的標準差 ${f2(PA.std)} 度，${pct(PA.frac_abs_gt_0p5)} 的影像超過正負零點五度，${pct(PA.frac_abs_gt_1)} 超過一度，最大大概 ${f2(Math.max(Math.abs(PA.min), PA.max), 1)} 度。` +
  '藍色是爬坡隊方法量到的 θ0，因為程式會丟掉超過一度的，所以比較窄。' +
  '這邊的結論是：KITTI 雖然大部分是平路，但每一張的角度不是零，常常有零點五度以上。');
img(s, path.join(KS, 'fig_kitti_distribution.png'), M, TOP, 8.3, 3.9, 'l');
text(s, '3D 標註等效角（每台車）', M + 8.5, TOP + 0.05, CW - 8.5, 0.35, {fontSize: 15, bold: true});
eq(s, EQ_ALPHA, 'α = arctan(e/z),  e = h − y', M + 8.5, TOP + 0.45, CW - 8.5, 0.9, 18);
box(s, ['z：車的距離；y：車底高度（KITTI 標註，相機座標往下為正）',
  'h：相機高 1.65 m；e：車底比相機正下方的水平面高多少',
  '每張影像用最小平方擬合成一個角度'], M + 8.5, TOP + 1.45, CW - 8.5, 2.4, {fontSize: 13});
table(s, [
  ['', '張數', '標準差', '|角度| > 0.5°', '|角度| > 1°', '|角度| > 2°', '最大'],
  ['3D 標註等效角（每張）', PA.n, f2(PA.std) + '°', pct(PA.frac_abs_gt_0p5), pct(PA.frac_abs_gt_1), pct(PA.frac_abs_gt_2), f2(Math.max(Math.abs(PA.min), PA.max), 1) + '°'],
  ['LIMES θ0（通過檢查）', TH.n, f2(TH.std) + '°', pct(TH.frac_abs_gt_0p5), pct(TH.frac_abs_gt_1), '—', f2(Math.max(Math.abs(TH.min), TH.max), 2) + '°'],
], {x: M, y: TOP + 4.05, w: CW, colW: [3.33, 1.3, 1.5, 1.6, 1.6, 1.4, 1.4], fontSize: 14, rowH: 0.45, redRows: [1]});

// 6 最壞情況
s = slide(`動機圖：KITTI ${PICK}（放進計畫書圖 1）`,
  '張老師要一張真實的、看得遠、紫線跟綠線差很多的圖當計畫書的動機圖，而且車道線要是爬坡隊的抓法。' +
  '我先用程式排序：爬坡隊方法有抓到自車道線、車道寬 2.8 到 4 公尺、同車道 25 公尺以外有車，再用那台車的標註算角度。' +
  '排在最前面的幾張，我一張一張看過，發現右邊那條其實是路緣，因為 KITTI 市區的路右邊常常沒有畫線，這正是上週老師挑出來的問題，所以那些我都不用。' +
  `最後選 ${PICK}：左邊虛線、右邊白色實線都是真的標線，看得很遠。同車道 ${PR0.z_far.toFixed(0)} 公尺的車，車底比相機正下方的水平面高 ${f2(PR0.e_far_m)} 公尺，換成地平線跟光心差 ${Math.abs(DPX).toFixed(0)} 個像素，大概 ${sg(PR0.a_img_deg)} 度。` +
  `爬坡隊方法在近場量到相機相對路面低頭 ${f2(PR0.nf_theta0_deg)} 度，方向一樣，所以這個落差大部分是車身俯仰，前方真正的坡度大約只有 ${f2(PR0.a_img_deg - PR0.nf_theta0_deg)} 度。` +
  `如果還假設路是平的、用車底推距離，這台 ${PR0.z_far.toFixed(0)} 公尺的車會被算成大約 ${zFlat.toFixed(0)} 公尺。`);
img(s, path.join(KS, 'fig_motivation_worst.png'), M, TOP, CW, 4.3);
text(s, `光心（紫）與前方路面地平線（綠）差 **${Math.abs(DPX).toFixed(0)} px（${sg(PR0.a_img_deg)}°）**；近場相機俯仰 θ0 = ${sg(PR0.nf_theta0_deg)}°，前方坡度約 ${sg(PR0.a_img_deg - PR0.nf_theta0_deg)}°`,
  M, TOP + 4.45, CW, 0.4, {fontSize: 17, align: 'center'});
text(s, `自動排序的前幾名右側多為路緣（非標線），已逐張目視排除；若假設路面水平並以車底推距離，${PR0.z_far.toFixed(0)} m 的車會被估成約 **${zFlat.toFixed(0)} m**`,
  M, TOP + 4.9, CW, 0.4, {fontSize: 14, color: MUTE, align: 'center'});

// 7 距離誤差
s = slide('角度誤差對距離的影響：越遠越大，而且不對稱',
  '接下來是誤差曲線。這是用車底接地點推距離的情況，鳥瞰圖跟地面版的 tight-fit 都屬於這一類。' +
  `同樣零點三度，10 公尺只差 ${f2(eb.error_table_m['0.3']['10'])} 公尺，50 公尺就差 ${f2(eb.error_table_m['0.3']['50'], 1)} 公尺。` +
  '實線是估太遠、虛線是估太近，估太遠那邊漲得比較快，而估太遠是危險的方向，因為系統會以為還有時間。' +
  `郭老師上週講的例子：實際 43 公尺被估成 50 公尺，對應的就是大約零點三度。`);
img(s, path.join(KS, 'fig_error_curve.png'), M, TOP, 7.4, 4.3, 'l');
const et = eb.error_table_m;
table(s, [
  ['Δθ', '10 m', '30 m', '50 m'],
  ...['0.1', '0.2', '0.3', '0.5', '1.0'].map(d => [`+${d}°`, f2(et[d]['10']), f2(et[d]['30'], 1), et[d]['50'] == null ? '—' : f2(et[d]['50'], 1)]),
], {x: M + 7.6, y: TOP + 0.1, w: 4.53, colW: [1.0, 1.1, 1.2, 1.23], fontSize: 14, rowH: 0.5, redRows: [3]});
text(s, '單位：公尺（估太遠的量）', M + 7.6, TOP + 3.2, 4.53, 0.35, {fontSize: 13, color: MUTE});
eq(s, EQ_ZEST, 'z_est = h / tan(arctan(h/Z) − Δθ)', M + 7.6, TOP + 3.55, 4.53, 0.95, 20);
text(s, 'h＝相機高 1.65 m，Z＝實際距離，Δθ＝角度誤差', M + 7.6, TOP + 4.5, 4.53, 0.35, {fontSize: 13, color: MUTE, align: 'center'});

// 8 補償
s = slide('補償：量得到當下角度，就能把誤差拉回來',
  '郭老師建議的補償。因為角度跟距離誤差的關係是確定的公式，所以只要每一幀量得到當下的角度，就可以直接反算回去，像學姊 SVD 那個補償一樣，是工程上的數值補償，不用要求相機一定要水平。' +
  `補償以後剩下的誤差，就只取決於角度量得多準。我用 KITTI 標註的角度分佈去模擬 50 公尺的情況：不補償的話，誤差中位數 ${f2(eb.no_comp_at_50m.median_abs, 1)} 公尺。` +
  `如果角度量測誤差是零點一度，中位數降到 ${f2(comp['0.1'].median_abs, 1)} 公尺；以目前爬坡隊方法跟標註比的差大概 ${f2(SIGM)} 度來算，還有 ${f2(comp[String(Math.round(SIGM * 1000) / 1000)]?.median_abs ?? NaN, 1)} 公尺。` +
  '所以補償的方向是對的，但要把角度量到零點一度等級，遠距離才會真的改善，這也是計畫書裡用車道線逐列量剖面要達成的目標。');
const sigKeys = Object.keys(comp).sort((a, b) => +a - +b);
table(s, [
  ['50 m 處', '|距離誤差| 中位數', '|距離誤差| 95%'],
  ['不補償（KITTI 實際角度）', f2(eb.no_comp_at_50m.median_abs, 1) + ' m', eb.no_comp_at_50m.p95_abs > 999 ? '超過地平線' : f2(eb.no_comp_at_50m.p95_abs, 1) + ' m'],
  ...sigKeys.map(k => [`補償後，角度量測誤差 ${f2(+k, 2)}°`, f2(comp[k].median_abs, 1) + ' m', f2(comp[k].p95_abs, 1) + ' m']),
], {x: M, y: TOP + 0.1, w: 8.2, colW: [4.0, 2.1, 2.1], fontSize: 15, rowH: 0.55, redRows: [2]});
text(s, '補償式（每一幀用量到的角度反算）', M + 8.5, TOP + 0.1, CW - 8.5, 0.35, {fontSize: 15, bold: true});
eq(s, EQ_ZCORR, 'Z_corr = h / tan(arctan(h/Z_est) + θ_meas)', M + 8.5, TOP + 0.5, CW - 8.5, 1.0, 18);
box(s, ['補償後只剩「角度量測誤差」', `目前 LIMES vs 標註：約 **${f2(SIGM)}°**`, '目標：**0.1° 等級**'],
  M + 8.5, TOP + 1.65, CW - 8.5, 2.1, {fontSize: 15, list: 'number'});
text(s, `不補償的 ${pct(eb.no_comp_at_50m.frac_horizon_or_beyond)} 影像在 50 m 處車底已落在地平線上方（角度超過 atan(1.65/50)≈1.9°），用接地點推不出距離。模擬假設量測誤差為常態分佈。`,
  M, TOP + 4.3, CW, 0.6, {fontSize: 13, color: MUTE});

// 9 反應時間
s = slide('系統安全反應時間上界',
  '郭老師說評審一定會問，這個系統來不來得及反應。我照老師的方法算：系統以為前車在 50 公尺，實際因為角度誤差只有比較近。' +
  `以時速 36 公里、零點三度為例，實際是 ${f2(R(36, 0.3).z_true, 1)} 公尺，照老師的簡化算法，不煞車到撞上是 ${f2(R(36, 0.3).t_total_simple_s, 1)} 秒。` +
  `如果再扣掉駕駛反應 1.5 秒跟煞車距離，減速度用每秒平方 6 公尺，系統的運算加警示要在 ${f2(R(36, 0.3).t_sys_max_s, 1)} 秒內完成。` +
  `車速到 70 公里就只剩 ${f2(R(70, 0.3).t_sys_max_s, 1)} 秒。我們的 GEMO3D 每幀大約 0.03 秒，所以運算本身來得及，真正吃掉時間的是距離估錯：零點三度在 36 公里時就吃掉 ${f2(R(36, 0.3).t_lost_by_error_s, 2)} 秒。`);
table(s, [
  ['車速', 'Δθ', '實際距離', '不煞車到撞上', '誤差吃掉的時間', '系統運算＋警示上界'],
  ...[36, 50, 70].flatMap(v => [0, 0.3, P95].map(d => {
    const r = R(v, d);
    return [`${v} km/h`, d === 0 ? '0°（無誤差）' : `${f2(d, 2)}°`, f2(r.z_true, 1) + ' m', f2(r.t_total_simple_s, 1) + ' s', f2(r.t_lost_by_error_s, 2) + ' s', r.t_sys_max_s > 0 ? f2(r.t_sys_max_s, 2) + ' s' : '來不及'];
  })),
], {x: M, y: TOP + 0.05, w: CW, colW: [1.6, 1.9, 1.9, 2.2, 2.2, 2.33], fontSize: 13, rowH: 0.38, redRows: [2]});
eq(s, EQ_TSYS, 't_sys ≤ (Z_true − V²/(2a)) / V − t_r', M, TOP + 3.95, 5.0, 1.15, 22);
box(s, ['系統估計距離 50 m；V＝車速；a＝減速度 6 m/s²；t_r＝駕駛反應 1.5 s',
  `${f2(P95, 2)}° 為 KITTI 標註等效角 |角度| 的 95 百分位`],
  M + 5.2, TOP + 3.95, CW - 5.2, 1.15, {fontSize: 13.5});

// 10 計畫書修改
s = slide('國科會計畫書修改（張老師的意見）',
  '最後是計畫書。張老師說圖一是 Claude 畫的不能直接貼，這週我用 PowerPoint 的圖形重畫，每個方塊跟箭頭都可以點開改，符號都改成真正的下標，像 Z 下標 raw、h 下標 2D。' +
  '表格方面，把跟能力矩陣重複的研究比較表、還有公式來源表刪掉，改寫成內文。虛擬碼原本是有行號跟外框的大表格，改成各五六行的演算法說明。' +
  '然後在 1.1 節加了剛剛那張 KITTI 最壞情況的圖跟統計數字當動機。其他文字我也有精簡，但這份是我跟 AI 一起改的，送出前我還要自己再從頭讀一次。');
img(s, path.join(PR, 'fig1_architecture.png'), M, TOP, 6.2, 4.6, 'l');
bullets(s, [
  '圖一：PowerPoint 原生圖形重畫（**可編輯原始檔**），符號改正規下標',
  '刪除表 1、表 3（改寫成內文），表格 12 → **10** 個',
  '虛擬碼大表格（各 20 行＋行號＋外框）→ **各 6 行演算法**',
  '1.1 節新增 **KITTI 實測動機圖**與統計',
  '貢獻、Rank-1 理由等條列精簡成段落',
], M + 6.5, TOP + 0.1, CW - 6.5, 4.6, {fontSize: 17});

// 11 結論與限制
s = slide('結論與限制',
  '總結一下。第一，角度數量級沒有算錯，平均很小，但單張會晃。第二，用 KITTI 全資料集看，每張的路面角度標準差大約零點六度，接近一成超過一度，所以不能只靠一個固定的校正角。' +
  '第三，這種角度在遠距離會造成很大的距離誤差，但因為關係是確定的，只要量得到當下角度就能補償，關鍵是角度要量到零點一度等級。第四，反應時間上界在 36 公里時大約兩秒。' +
  '限制的部分：標註算的角度包含車底標註本身的誤差，近距離尤其明顯；爬坡隊這次用的是公開權重，只到 20 公尺；反應時間是用簡化的煞車模型。');
box(s, [{t: '結論', o: {bold: true, fontSize: 18}},
  `角度數量級沒有錯：平均 ${sg(+KIT.mean_deg)}°，單張標準差 ${f2(KIT.std_deg)}°`,
  `KITTI 全資料集每張路面角度標準差 **${f2(PA.std)}°**，**${pct(PA.frac_abs_gt_1)}** 超過 ±1° → 需要逐幀量角度`,
  `角度→距離關係確定，可補償；角度量到 0.1° 時 50 m 誤差中位數約 **${f2(comp['0.1'].median_abs, 1)} m**`,
  `36 km/h、0.3°：系統運算＋警示上界約 **${f2(R(36, 0.3).t_sys_max_s, 1)} s**`], M, TOP + 0.1, CW, 2.5, {fontSize: 17});
box(s, [{t: '限制', o: {bold: true, fontSize: 18}},
  '3D 標註等效角包含標註本身的誤差（車底高度約 ±0.1 m，近距離換成角度時放大）',
  'LIMES 用公開 CULane 權重，只到 20 m；且會拒絕 |θ0| > 1° 的近場量測',
  '補償效果是用量測誤差的常態分佈模擬，不是實際接上 GEMO3D 重跑；反應時間為簡化煞車模型',
  'KITTI 物件資料是不連續影像，不是行車時序'], M, TOP + 2.75, CW, 2.4, {fontSize: 15, fill: {color: 'FFF4E5'}});

// 12 下一步
s = slide('下一步',
  '下一步我排了五個，照優先順序。第一個是 GEMO3D 在 KITTI 上 AP 幾乎是零的問題，上次診斷是 tight-fit 把距離推遠，所以要關掉 tight-fit 重跑一次 AP。' +
  '第二個是把爬坡隊量到的每一幀角度真的接進 GEMO3D 做補償，在 KITTI 上算補償前後的距離誤差，不只是模擬。' +
  '第三個是跟爬坡隊拿他們在 OpenLane 微調的權重，這樣可以量到 45 公尺，遠處的坡度才量得到。' +
  '第四個是地平線量測工具，車道線已經改成爬坡隊的抓法，接下來要把 13 張 KITTI 一張一張人工確認。' +
  '第五個是計畫書我自己再從頭讀一遍，第十、十一張圖裡面還有純文字的下標，也要重畫。');
numbered(s, [
  'KITTI 關閉 tight-fit 重跑 AP（GEMO3D 在 KITTI AP≈0 的主因）',
  '把爬坡隊量到的逐幀角度接進 GEMO3D 補償，實測補償前後的距離誤差',
  '向爬坡隊取得 OpenLane 微調權重（ft_B_full_ep10），量到 45 m 的遠處坡度',
  '地平線量測工具已改用爬坡隊車道線：13 張 KITTI 逐張人工確認',
  '計畫書：自己通讀再改；重畫圖 10、11（舊圖 9、10）內的純文字下標',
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
