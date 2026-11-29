# 會議交辦成果 2026-11-29

## 先看重點

1. 真正重跑CARLA對向五角度：317張新影像、KITTI打包、GEMO3D推論完成。study_id=pitch_oncoming_20261129_v1，專用CARLA 0.9.15-dirty埠2012，已停止本次模擬器。
2. 五角度共同成功位置62筆。水平前向深度MAE：−10° 1.3045m、−5° 1.0534m、0° 0.7885m、+5° 2.3221m、+10° 7.2630m。
3. 真實KITTI歷史unknown_hwl預測3769張重新評估，僅Car、2D IoU≥0.3一對一配對。5–40m相機Z的9754筆配對MAE 12.8753m。不是本次KITTI新推論，兩資料集設定未完全相同，不能把誤差歸因於pitch。各距離及IoU≥0.5敏感度見CSV/JSON。
4. Word報告含中文曲線、真值照片、比較表、整合構想、講稿與名詞。俊翔原報告仍待取得，整合方案是本專案提案，不能冒稱已閱讀或已接入。

## 交付

- GEMO3D_俯仰角實驗報告與講稿.docx：主要報告，附五至六分鐘講稿。
- 中文講稿與名詞.md：可直接閱讀／練習。Overtake通常指超車，本研究舊場景是同向相鄰車道固定位置取樣，未做完整換道超車。
- distance_bias_zh.png：教授指定的真實距離對帶正負誤差曲線。
- kitti_comparison_zh.png、comparison.csv：相同相機Z指標與分箱比較。
- rerun/：新實驗逐筆真值與誤差、照片、摘要與來源hash。
- kitti_matches.csv、kitti_coverage.csv：配對結果與未配對數。
- inference_source_hashes.json、runtime.json、run_records/：核心Python與選定權重hash、版本與每角度執行紀錄。非所有第三方程式的完整封存。

## 評估定義

主曲線採水平相機前向深度，跨角度以manual_gap_m及世界位置差<0.02m核對後取共同成功配對。新317張全數檢查RGB非空、尺寸、pitch、標註、校正檔及預測存在，並驗證誤差算術與模型hash未改。來源KITTI配對以完整GT投影外框匹配，與歷史pairs.csv匹配方法不同，數量不可直接互換。

跨資料集表另統一為相機光軸Z，使用各組5–10、10–20、20–30、30–40m成功配對，不是跨資料集同車配對。光軸Z和水平前向深度在非零pitch下不同，兩者不得混用。KITTI未採官方難度過濾或AP計算，也未以真值角度驗證。

## 操作與重現

新生成遵循mono3d-pitch-study/code/run_pitch_variant.sh，環境變數PITCH_SCENARIO=oncoming、PITCH_STUDY_ID=pitch_oncoming_20261129_v1、PITCH_CARLA_PORT=2012。先0° dry-run及execute，檢查後執行其餘四角度。原腳本拒絕覆寫，下一輪須另選study ID。

分析：build_pitch_evidence.py --oncoming-study pitch_oncoming_20261129_v1 --output results/pitch_meeting_20261129/rerun；compare_kitti_pitch.py；prepare_pitch_meeting_figures.py；validate_pitch_meeting.py。分析使用mono3d Python環境與MPLCONFIGDIR=/tmp/gemo3d-mpl。Word以bundled Python執行build_pitch_meeting_report.py。

## 尚缺什麼

沒有新增pitch補償模型；尚需核對俊翔組報告，驗證已知姿態修正，再比較估計姿態修正與殘差補償。真實KITTI需對齊推論設定與姿態；三車型、其他場景新一輪、坡道及轉彎皆未完成。已有局部水平化pilot但這次未重跑，不混入本次成果。

## 文件驗收

Word共9頁，已以bundled LibreOffice與Poppler轉圖並逐頁檢查，無溢頁、空白頁或標題底線。以既有snap core24的相容函式庫解決系統GLIBC版本差異；未使用桌面LibreOffice。QA圖與PDF僅保留本機暫存，不加入交付包。

## 2026-11-29 PPT 與 Word 雲端交付

已將 [9頁PPT（逐頁中文講稿）](https://docs.google.com/presentation/d/1LZ2-JeIXGnVAZ5MSsnfCZu7U1gsGp21I/edit?usp=drivesdk&ouid=113553504889928293991&rtpof=true&sd=true) 與 [Word報告及講稿](https://docs.google.com/document/d/1ILr-HF7F7AYDee70LWEFD1Dr8Cj_rjER/edit?usp=drivesdk&ouid=113553504889928293991&rtpof=true&sd=true) 分別上傳至使用者明確確認的 GEMO3D-finals 資料夾。大小分別為 695,370 / 830,586 bytes；名稱、大小及父資料夾已回讀核對，本機 SHA256 見 results/cloud_upload_2026-11-29_ppt_word.json，遠端 checksum 未提供。PPT 結構、版面、重新匯入及9頁備忘稿驗證通過，逐頁預覽已檢視。原Word成果包及分享範圍保留。

本次只整理交付，未重跑或更改實驗；俊翔組報告、幾何修正驗證、三車型泛化與同設定KITTI仍待完成。PPT及產製程式位於 results/pitch_meeting_20261129/presentation/。
