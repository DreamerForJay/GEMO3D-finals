# kitti_lane_slope：KITTI 全資料集坡度／俯仰統計（12/13 會議）

回應 12/13 會議中郭教授與張英超教授的意見。結果都放在 `results/kitti_slope_20261213/`。

| 腳本 | 做什麼 | 環境 |
|---|---|---|
| `run_limes_kitti.py` | 用爬坡隊 LIMES（[lane-width-road-elevation](https://github.com/White-Whale-0808/lane-width-road-elevation)，commit cf831bb）的車道線流程跑完 KITTI object training 7481 張，得到每張的近場相機俯仰 θ0 與 20 m 內的坡度剖面 | `~/Documents/ext/limes-venv`（mono3d 環境＋addict/shapely/yapf） |
| `kitti_label_elevation.py` | 不靠車道線：由 KITTI 3D 標註的車底高度與深度，算每台車、每張影像前方路面相對光軸的等效角 | mono3d |
| `analyze_limes.py` | 整合兩者、挑最壞情況，畫動機圖與分佈圖 | limes-venv（會重跑一張影像取車道線） |
| `angle_consistency.py` | 核對「圖 ±0.6° vs 表 −0.04°」：同一份資料重算平均／標準差／最小／最大 | mono3d |
| `error_budget.py` | 角度誤差→距離誤差、補償殘差、系統反應時間上界 | mono3d 或 limes-venv |

## LIMES 安裝（repo 外）

```bash
git clone --depth 1 https://github.com/White-Whale-0808/lane-width-road-elevation.git ~/Documents/ext/lane-width-road-elevation
git clone --depth 1 https://github.com/Turoad/CLRNet.git ~/Documents/ext/CLRNet
# culane_dla34.pth：CLRNet GitHub Releases（models/culane_dla34.pth.zip）解壓到 ~/Documents/ext/CLRNet/
echo "CLRNET_ROOT=$HOME/Documents/ext/CLRNet" > ~/Documents/ext/lane-width-road-elevation/.env
python -m venv --system-site-packages ~/Documents/ext/limes-venv   # 用 mono3d 的 python
~/Documents/ext/limes-venv/bin/pip install addict shapely yapf
```

## 必須保留的限制

- 用的是 CLRNet **公開 CULane 權重**，不是爬坡隊在 OpenLane 微調的 `ft_B_full_ep10.pth`；依其設定只輸出到 20 m，遠處被畫成平的。
- LIMES 會拒絕 |θ0| > 1° 的近場量測（假設相機大致水平），所以 θ0 分佈被截在 ±1°。
- KITTI 主點不在影像中心；先平移影像讓主點落在中心（純平移、焦距不變）再縮放到 512×1024。相機高取 1.65 m。
- 標註等效角 = 相機俯仰＋路面坡度的合效果，且含標註車底高度誤差（約 ±0.1 m，近距離換成角度時放大）。
- KITTI object 是不連續影像，LIMES 每張獨立量車道寬（`single_frame`），沒有跨幀卡爾曼。
