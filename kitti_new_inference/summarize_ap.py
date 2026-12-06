# 讀 KITTI 官方評估輸出（plot/car_detection_3d.txt、car_detection_ground.txt），算 AP_R40（Easy/Moderate/Hard）
import sys, pathlib
plot = pathlib.Path(sys.argv[1])
for name, label in (('car_detection_3d.txt', 'AP3D (R40)'), ('car_detection_ground.txt', 'APBEV (R40)')):
    p = plot / name
    if not p.exists():
        print(label, '找不到', p); continue
    rows = [list(map(float, l.split())) for l in p.read_text().splitlines() if l.strip()]
    rows = rows[1:] if len(rows) == 41 else rows      # R40：去掉 recall=0 那一點
    cols = list(zip(*rows))[1:4]
    print(label, ' Easy %.2f  Moderate %.2f  Hard %.2f' % tuple(100 * sum(c) / len(c) for c in cols))
