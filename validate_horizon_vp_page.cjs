// 驗證 results/horizon_vp_tool/index.html：離線載入、拖曳、方向鍵、還原、排除、比較頁、無錯誤
// 用法：node validate_horizon_vp_page.cjs [截圖資料夾]
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('/home/e114/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const shots = process.argv[2] || '/tmp';
(async () => {
  const browser = await chromium.launch({headless: true, executablePath: '/opt/google/chrome/chrome', args: ['--no-sandbox']});
  const page = await browser.newPage({viewport: {width: 1600, height: 1000}}), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('file://' + path.join(__dirname, 'results/horizon_vp_tool/index.html'));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await page.screenshot({path: path.join(shots, 'hvp_1_learn.png'), fullPage: true});

  await page.click('nav.tabs button[data-tab=measure]');
  await page.waitForFunction(() => document.getElementById('rPitch').textContent.includes('°'));
  const p0 = await page.textContent('#rPitch');
  // 拖曳右線第一個控制點往上 20px（影像座標）
  const pt = await page.evaluate(() => {
    const e = HVP_DATA[0], l = e.auto_lines[1][0], r = document.getElementById('cv').getBoundingClientRect();
    return {x: r.left + l[0] * r.width / e.W, y: r.top + l[1] * r.height / e.H, s: r.height / e.H};
  });
  await page.mouse.move(pt.x, pt.y); await page.mouse.down();
  await page.mouse.move(pt.x + 5, pt.y - 20 * pt.s, {steps: 5});
  await page.screenshot({path: path.join(shots, 'hvp_2_drag.png')});
  await page.mouse.up();
  const p1 = await page.textContent('#rPitch');
  assert.notEqual(p0, p1, 'drag should change pitch');
  assert((await page.textContent('#list')).includes('已調整'));
  // 方向鍵微調
  await page.keyboard.press('ArrowDown');
  assert.notEqual(await page.textContent('#rPitch'), p1, 'arrow key nudges');
  // 還原
  await page.click('#bReset');
  assert.equal(await page.textContent('#rPitch'), p0, 'reset restores auto');
  // 數值輸入（在「進階」摺疊區內）
  await page.click('details.card summary');
  await page.fill('#coords input >> nth=0', '10'); await page.dispatchEvent('#coords input >> nth=0', 'change');
  await page.click('#bReset');
  // 切到 KITTI 並排除一張
  await page.click('.item >> nth=5');
  await page.click('#bEx');   // 排除後自動跳到下一張未看的
  assert((await page.textContent('#list')).includes('排除'));
  assert((await page.textContent('#progTxt')).includes('排除 1'));
  await page.click('#bOk');   // 確認後自動跳下一張
  assert((await page.textContent('#progTxt')).includes('確認 1'));
  await page.click('#bEdit');
  assert(await page.isVisible('#editBar'), 'edit bar shows');
  await page.check('#showH');
  await page.screenshot({path: path.join(shots, 'hvp_3_measure.png'), fullPage: true});
  await page.evaluate(() => localStorage.clear());
  // 確認持久化
  await page.reload();
  await page.click('nav.tabs button[data-tab=compare]');
  const summary = await page.textContent('#summary');
  assert(summary.includes('方法可信') && summary.includes('KITTI 俯仰角') && summary.includes('與 CARLA 0° 相比'));
  await page.screenshot({path: path.join(shots, 'hvp_4_compare.png'), fullPage: true});
  // 下載按鈕
  for (const id of ['#bCsv', '#bChart', '#bJson']) {
    const [d] = await Promise.all([page.waitForEvent('download'), page.click(id)]);
    assert(d.suggestedFilename().length > 0);
  }
  await page.setViewportSize({width: 1100, height: 900});
  await page.click('nav.tabs button[data-tab=measure]');
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no horizontal overflow');
  assert.deepStrictEqual(errors, []);
  console.log('PASS', JSON.stringify({auto: p0, dragged: p1, summary: summary.slice(0, 200)}));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
