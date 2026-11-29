# 圖5模型組成重建與俯仰補償查核（2026-11-29）

## 結論

現有主線未完成相機pitch補償。論文3.3.2假設pitch/roll=0、忽略坡度；compensation.py的插值輸入只有車輛角度與z_raw，沒有相機pitch維度。pipeline會讀取外參並施加地面約束，但這不等於修正高度比例或完整三軸框姿態。PitchLab的座標查核SOP明示校正推論尚未執行；make_level_assumption.py僅改metadata，不是影像去俯仰。

## 找到的圖5對應資料

使用者Drive資料夾直接子項為論文DOCX及PDF，未列出原始擬合CSV或繪圖腳本。
論文：https://drive.google.com/file/d/1hqpspPz32pJ793_-s1BeKXVpCAPegX2W/view

本機三個既有PKL含b_theta、coeffs_a_theta、basis_curves_C、angle_grid、depth_grid、rho_grid。此處直接匯出因子（非重新擬合），用b+a*C重建R_reconstructed_grid，三車型最大殘差皆0。PNG/SVG及6份CSV可供後續圖表使用，腳本export_rank1_components.py。未複製模型權重。

這是本機模型組成重畫，不聲稱是論文原圖：本機第一成分能量Compact97.192%、Sedan98.622%、SUV98.926%，論文表1為95.11%、98.55%、98.94%，存在版本或計算定義差異。a和C可同時反號而不改變乘積；不要只比較單條曲線正負判斷是否相同。

模型宣告z_model=z_raw，但used_columns同時記錄depth_col=center_depth_m、raw_depth_col=depth_from_2d_bbox_h_m。原訓練腳本/CSV仍需查核，不能僅憑標籤斷定原建模軸已驗證。各模型hash與欄位記錄在validation.json。

論文3.3.3定義h3D,proj為通過車輛幾何中心的直立線段兩端投影高度。這補足文字定義；仍不等同取得並驗證原始生成腳本。

## 建議補償路線（尚未實作或驗證）

優先建立水平虛擬相機：使用已知相機姿態（先用CARLA metadata做oracle驗證）與內參，將原影像用H=K_level R_level_from_camera inv(K_camera)重映射；同相機中心純旋轉，先處理鏡頭畸變。重新偵測與估角，再套既有水平Rank-1模型；所有3D中心、完整框角點及道路平面須轉回一致座標評估。不僅變換2D bbox角點或覆寫metadata。邊緣無效區、插值與截斷也要記錄。

若水平化後仍有穩定殘差，再評估pitch條件化模型q_c(theta,Zraw,phi)=b_c(theta,phi)+sum_k a_ck(theta,phi) C_ck(rho(Zraw))。此為候選模型，不預設rank1一定足夠。先取phi=-10,-5,0,5,10度，留出中間角度及獨立序列驗證，並按場景/車型分割避免相鄰影格洩漏。

重要：非零pitch時，直立中心線段兩端通常深度不同，h3D,proj不再簡單等於fyH/Z。因此不能只把pitch加入原r=h2D/h3D,proj後仍直接假設Zcorr=Zraw*r。若在傾斜相機直接建模，可明確用q=Z_ref/Z_raw作深度倍率目標；或另建立精確投影反解。兩者需區分命名與深度座標。

Pilot：同一批0度與+10度資料，對比原流程／水平化／後續殘差模型（若有）；0度幾何變換須為identity，oracle姿態與估計姿態分開。記錄深度及中心誤差、道路平面BEV、完整配對與漏檢，不改寫舊指標或舊預測。

參考：OpenCV純旋轉單應性說明 https://github.com/opencv/opencv/blob/4.x/doc/tutorials/features2d/homography/homography.markdown

本次只完成查核與因子匯出，未宣稱俯仰補償已改善準確率。
