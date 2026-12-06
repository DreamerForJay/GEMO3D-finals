"""學姊 CARLA 776 張的瀏覽用總覽圖（每組一張大圖）與四組範例圖。

輸入：results/horizon_report_20261206/senior_carla_horizon.csv（每張影像路徑與量到的地平線）
輸出：
  results/horizon_report_20261206/senior_776/<組>.jpg   每組全部影像縮圖，綠線＝量到的地平線，紫虛線＝cy
  results/horizon_report_20261206/fig_senior_groups.png 四組各一張範例（標目標車型）
用法：MPLCONFIGDIR=/tmp/gemo3d-mpl python make_senior_776_sheets.py
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'results/horizon_report_20261206')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()

GROUPS = [('sed', 'Sedan：Dodge Charger'), ('sed_lincoln', 'Sedan：Lincoln MKZ'),
          ('suv', 'SUV：Audi e-tron'), ('com', '小型車：Mini Cooper')]
GREEN, PURPLE = (0, 200, 0), (150, 60, 220)

rows = defaultdict(list)
with open(os.path.join(OUT, 'senior_carla_horizon.csv'), encoding='utf8') as f:
    for r in csv.DictReader(f):
        rows[r['set']].append(r)


def dashed(draw, y, w, color, width, dash=10):
    for x in range(0, w, dash * 2):
        draw.line([(x, y), (min(x + dash, w), y)], fill=color, width=width)


def annotate(img, v, cy, width):
    d = ImageDraw.Draw(img)
    s = img.height / 375
    d.line([(0, v * s), (img.width, v * s)], fill=GREEN, width=width)
    dashed(d, cy * s, img.width, PURPLE, width, dash=max(4, 10 * width))
    return img


os.makedirs(os.path.join(OUT, 'senior_776'), exist_ok=True)
font = ImageFont.truetype(FONT, 26)
small = ImageFont.truetype(FONT, 14)
TW, TH, COLS = 310, 94, 8
for key, name in GROUPS:
    rs = sorted(rows[key], key=lambda r: r['image'])
    n = len(rs)
    nrow = (n + COLS - 1) // COLS
    sheet = Image.new('RGB', (COLS * TW, nrow * (TH + 18) + 60), 'white')
    d = ImageDraw.Draw(sheet)
    vs = [float(r['horizon_y_px']) for r in rs]
    d.text((10, 14), f'學姊 CARLA｜目標車 {name}｜{n} 張｜相機 0°、高 1.65 m｜綠線＝量到的地平線，紫虛線＝光心 cy＝{float(rs[0]["cy"]):.1f} px'
           f'｜地平線平均 {sum(vs)/n:.1f} px', fill='black', font=font)
    for i, r in enumerate(rs):
        im = Image.open(r['src']).convert('RGB').resize((TW - 6, TH))
        annotate(im, float(r['horizon_y_px']), float(r['cy']), 2)
        x, y = (i % COLS) * TW, 60 + (i // COLS) * (TH + 18)
        sheet.paste(im, (x + 3, y + 16))
        d.text((x + 4, y), f"{r['image']}  v={float(r['horizon_y_px']):.1f}  {float(r['pitch_up_est_deg']):+.2f}°", fill='black', font=small)
    p = os.path.join(OUT, 'senior_776', f'{key}.jpg')
    sheet.save(p, quality=80)
    print(p, sheet.size)

# 四組範例
fig, axes = plt.subplots(2, 2, figsize=(14, 4.9))
for ax, (key, name) in zip(axes.flat, GROUPS):
    r = sorted(rows[key], key=lambda r: r['image'])[0]
    im = annotate(Image.open(r['src']).convert('RGB'), float(r['horizon_y_px']), float(r['cy']), 3)
    ax.imshow(im)
    ax.set_title(f'目標車 {name}（{len(rows[key])} 張）　範例 {r["image"]}：地平線 {float(r["horizon_y_px"]):.1f} px', fontsize=12)
    ax.axis('off')
fig.text(0.5, 0.01, '四組的相機完全相同（高 1.65 m、俯仰 0°），差別只在前方被偵測的目標車。綠線＝量到的地平線，紫虛線＝光心 cy',
         ha='center', fontsize=12)
fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=1.6)
p = os.path.join(OUT, 'fig_senior_groups.png')
fig.savefig(p, dpi=130)
print(p)
