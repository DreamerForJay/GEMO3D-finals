"""Create a Chinese meeting report with figures, definitions and speaking script."""
from pathlib import Path
import json,csv
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
R=Path(__file__).resolve().parent;O=R/'results/pitch_meeting_20261129';N=O/'rerun'
s=json.loads((N/'summary.json').read_text())['oncoming'];k=json.loads((O/'kitti_summary.json').read_text());co=list(csv.DictReader((O/'comparison.csv').open()))
doc=Document();sec=doc.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=sec.bottom_margin=Inches(.7);sec.left_margin=sec.right_margin=Inches(.8)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption']:
 st=doc.styles[name];st.font.name='Noto Sans CJK TC';st.font.color.rgb=RGBColor(0,0,0);st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Noto Sans CJK TC')
doc.styles['Normal'].font.size=Pt(11);doc.styles['Normal'].paragraph_format.space_after=Pt(6);doc.styles['Normal'].paragraph_format.line_spacing=1.13
doc.styles['Title'].font.size=Pt(23);doc.styles['Heading 1'].font.size=Pt(17);doc.styles['Heading 2'].font.size=Pt(13)
def p(t):doc.add_paragraph(t)
def h(t):doc.add_heading(t,1)
def page(t):
 pp=doc.add_heading(t,1);pp.paragraph_format.page_break_before=True
def pic(name,width=6.5):doc.add_picture(str(O/name),width=Inches(width))
def table(head,rows):
 t=doc.add_table(rows=1,cols=len(head));t.style='Table Grid'
 if head[0]=='英文':
  t.autofit=False
  for col,w in zip(t.columns,[1.35,1.10,4.0]):col.width=Inches(w)
 for c,v in zip(t.rows[0].cells,head):
  c.text=v;sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EEF2F5');c._tc.get_or_add_tcPr().append(sh)
 for row in rows:
  for c,v in zip(t.add_row().cells,row):c.text=str(v)
 for row in t.rows:
  for c in row.cells:
   for pp in c.paragraphs:
    pp.paragraph_format.space_after=Pt(4)
    for run in pp.runs:run.font.size=Pt(10)
 return t
case=s['cases'];newn=sum(v['total'] for v in case.values());mae0=case['p00']['absolute_error_m'];mae10=case['p10']['absolute_error_m']
doc.add_paragraph('GEMO3D 相機俯仰角與測距誤差',style='Title');p('會議成果報告與中文講稿　2026 年 11 月 29 日')
h('先看這次得到什麼')
p(f'我們重新啟動 CARLA，完成對向場景的 −10°、−5°、0°、+5°、+10° 資料生成與 GEMO3D 推論，共 {newn} 張影像。比較五角度共同成功配對的 {s["common_positions"]} 個位置，0° 的深度平均絕對誤差為 {mae0:.2f} 公尺，+10° 為 {mae10:.2f} 公尺。完整距離曲線見第 3 頁。')
p(f'真實 KITTI 另以 {k["frames"]:,} 張影像的歷史預測重算。5 至 40 公尺內，成功配對的 {k["bins"]["5-40"]["n"]:,} 輛 Car，測距 MAE 為 {k["bins"]["5-40"]["mae_m"]:.2f} 公尺。這是誤差量級比較，還不能歸因於俯仰角，因為 KITTI 的姿態及兩批推論設定尚未對齊。')
p('目前的證據支持優先處理俯仰角，但還不能宣稱新補償已完成。下一步先用已知角度驗證幾何修正，再接車道線估角度，最後才判斷是否需要額外的誤差補償。')
h('四項會議交辦的狀態')
table(['交辦','本次成果','仍待完成'],[['CARLA 五角度重跑',f'對向場景 {newn} 張新資料與推論','三車型與其他場景新一輪驗證'],['距離與誤差曲線','帶正負偏差曲線及逐筆資料','修正後的獨立測試'],['與真實 KITTI 比較','相同 Z 指標及距離分箱比較','同設定重跑與相機姿態查核'],['俊翔組方法整合','列出介面、接入點與驗證方法','取得並閱讀原報告後核對']])
p('閱讀順序：先看第 3 頁的曲線與第 5 頁的比較，再看第 4 頁實際影像。第 6 頁是整合構想，第 7 至 8 頁可直接用來練習報告。')
page('實驗設定與名詞')
p('本次先隔離上下俯仰角，只改相機 pitch。目標車是 Dodge Charger 2020，場景為 Town01 的直線對向接近。相機安裝高度 1.65 公尺、seed 40、距離取樣約 5 至 40 公尺。影像輸出 1242 × 375，fx 與 fy 為 721.5377 像素。')
p('每個角度最多取 64 個固定位置。車輛以受控擺放方式取樣，沒有用這組影像研究加速度或完整超車動作。新實驗編號 pitch_oncoming_20261129_v1，原始資料與舊實驗保留。')
p('模型端沿用水平相機假設與固定地面高度 1.65 公尺，使用 YOLO11l、EgoNet 尺寸及既有 Sedan 補償。目的在量出姿態不匹配的影響，尚未加入新的 pitch 補償。程式與權重雜湊另存以利重現。')
table(['英文','中文','在這份報告的意思'],[['Pitch','俯仰角','鏡頭上下偏轉。本次 CARLA 正值朝上、負值朝下。'],['Yaw','朝向角','車輛左右朝向。本次不新增轉彎變因。'],['Oncoming','對向接近','目標車車頭朝向鏡頭，以距離取樣。'],['Overtake','超車','舊資料名稱。實際是同向相鄰車道位置取樣，不含完整換道超車。'],['Ground truth 或 GT','真值','CARLA 幾何標註或 KITTI 的參考標註。'],['Bias','帶正負偏差','預測減真值。正值估太遠，負值估太近。'],['MAE','平均絕對誤差','先去掉正負號再平均，數字越小越好。'],['RMSE','均方根誤差','較重視少數大誤差。不是一般平均偏差。'],['IoU','交集除以聯集','2D 框配對門檻使用 0.3，不是本次的測距指標。'],['SVD','奇異值分解','一種矩陣分解工具。此次尚未決定用它建立新補償。']])
page('距離增加時誤差如何變化')
p('下圖每一條線是一個相機角度。橫軸是真實的水平相機前向距離，縱軸是預測減真值。零線上方代表估太遠，下方代表估太近。曲線只比較五角度共同成功配對且世界位置一致的樣本。')
pic('distance_bias_zh.png')
table(['相機角度','總影像','共同位置數','深度 MAE 公尺','平均偏差 公尺'],[[f'{v["pitch"]:+}°',v['total'],s['common_positions'],f'{v["absolute_error_m"]:.3f}',f'{v["signed_error_m"]:+.3f}'] for v in case.values()])
p('讀圖時先看同一距離下各角度的差，再看一條線是否隨距離擴大。局部跳動可能同時受偵測框、朝向或尺寸估計影響。不能只用平均偏差下結論，因為正負值會互相抵銷。')
p('曲線有規律，只代表可以提出補償假說。若以此資料擬合補償，必須另外保留不同距離段、場景或車型驗證，不能用同一批資料同時訓練和證明成效。')
page('相同位置的實際影像')
p('取五角度共同位置中最接近 20 公尺的一筆。以下展示俯視、水平與仰視三種相機姿態。綠虛線為 GT 投影外框，紅實線為模型 2D 框。GT 是真值，Pred 是預測，Bias 是預測減真值。')
im=Image.open(N/'oncoming_images.jpg')
for i,label in [(0,'−10° 向下俯'),(2,'0° 水平基準'),(4,'+10° 向上仰')]:
 dest=O/f'frame_{i}.jpg';im.crop((0,i*445,1242,(i+1)*445)).save(dest,quality=94);doc.add_picture(str(dest),width=Inches(6.5))
p('完整五角度圖與原始來源位於成果資料夾。框的位置接近，不代表測距一定準確；3D 距離仍可能因幾何假設與姿態估計而偏移。')
page('CARLA 與真實 KITTI 的誤差量級')
p('這一頁統一使用相機光軸方向的 Z 距離，單位公尺，並以相同 Car 類別及 2D IoU ≥ 0.3 配對。這與第 3 頁為隔離 pitch 使用的水平前向距離不同，不能直接混用兩頁數字。')
pic('kitti_comparison_zh.png')
trs=[]
for b in ['5-10','10-20','20-30','30-40']:
 vals=[next(x for x in co if x['distance_bin']==b and x['dataset']==ds and x['pitch']==a) for ds,a in [('CARLA','0'),('CARLA','10'),('KITTI','unknown')]]
 trs.append([b]+[f'{float(x["mae"]):.2f} / {x["n"]}' for x in vals])
table(['真值區間 公尺','CARLA 0°','CARLA +10°','真實 KITTI'],trs)
p('表格每格為 MAE 公尺／成功配對樣本數。使用各組分箱成功配對，並非跨資料集逐車配對。KITTI 的全部影像共有 14,385 個 Car 真值、19,327 個 Car 預測，配對 12,623 筆；未配對不算成零誤差。')
p(f'門檻敏感度：KITTI 改用 IoU ≥ 0.5 時，5–40 公尺的 MAE 為 {k["iou_0_5_sensitivity"]["5-40"]["mae_m"]:.2f} 公尺，n={k["iou_0_5_sensitivity"]["5-40"]["n"]:,}。這些是歷史 unknown_hwl 預測，不是這次重跑或官方 KITTI AP 成績。')
p('限制：兩批模型設定與車型分布不同，KITTI 尚未依遮擋、截斷、路面坡度或已知 pitch 分層。這張表可回答誤差是否值得處理，不能證明 KITTI 的誤差由俯仰角造成。')
page('車道線估角度的整合構想')
p('俊翔組原報告的線型、角度定義及限制仍待確認。以下是依 GEMO3D 現有程式提出的接入方案，尚未實作成正式功能，也不代表俊翔組的方法。')
pic('integration_zh.png')
doc.add_heading('先把角度的定義對齊',2)
p('候選輸入是已知內參的去畸變影像、車道線或道路邊線。若假設道路局部平坦、線條平行、roll 已知，可由消失方向推估相機與路面的相對 pitch。只有一個消失方向時，不能直接恢復任意道路平面的全部姿態。道路坡度、相機安裝角與相對俯仰角必須分清楚。')
p('建議介面輸出 pitch_deg、confidence、timestamp 與 angle_reference。分別代表角度、可信程度、時間戳與參考座標。要約定正負號及單位，並用 CARLA 已知 ±5°、±10° 驗證；低信心或沒有線時應回退並標記，不可默認角度可靠。')
doc.add_heading('幾何端有兩個可驗證的接入方式',2)
p('方案 A 把路面法向量與相機高度交給幾何求解，所有回投影與精修都使用相同座標。pipeline.py 的 fixed_ground_y 分支會優先採固定 Y，需檢查此分支與後續 front_w2s 使用，不能只替換 metadata 就說完成。')
p('方案 B 用純旋轉映射 H = K_level R_level←camera K_camera⁻¹ 將影像變成虛擬水平相機，再重新偵測與推論，最後把結果轉回評估座標。此方法需處理影像裁切、空白區與可見範圍，不是只旋轉最後的預測數字。')
p('先比較未修正、已知 GT 角度修正、車道線估角度修正，再檢查是否有剩餘規律。若要做角度與距離的殘差補償，推論端只能輸入預測距離，不能拿真實距離查表。')
p('既有局部水平化 pilot 可作為下一步查核入口，但本次尚未重新認證其校正推論，不將舊 pilot 數字列為本次新成果。')
page('中文報告講稿')
speech=[('開場 約四十秒',f'老師，這次我先依照會議決議，只處理鏡頭上下俯仰，暫時不混入轉彎。我重新生成五個角度的 CARLA 影像，並重新跑 GEMO3D，共 {newn} 張。今天帶來距離誤差曲線、真實 KITTI 的分距離比較，以及車道線角度接入的初步構想。'),('實驗設計 約五十秒','這次的對向場景，英文叫 oncoming，就是目標車的車頭朝著相機。我們固定車型、路段、相機高度與距離位置，只改鏡頭角度。舊資料有 overtake，通常翻成超車，但那組其實是同向相鄰車道的距離取樣，沒有真的做完整換道超車，所以我會用中文場景名稱說明。'),('帶老師看曲線 約一分鐘',f'請看橫軸，這是真實距離。縱軸是預測減真值，所以正的代表估太遠，負的代表估太近。每條線是一個相機角度。五角度共同位置分析中，水平時 MAE 是 {mae0:.2f} 公尺，向上十度是 {mae10:.2f} 公尺。MAE 是把每次誤差先取絕對值再平均。這裡要看的是同距離下角度改變造成的差，以及誤差是否隨距離變大。'),('帶老師看照片 約四十秒','這幾張照片是同一個距離位置，不是挑每個角度最好的一張。綠虛線是真值投影外框，紅實線是模型的二維框。旁邊 GT 是真值，Pred 是預測，Bias 是帶正負偏差。二維框看起來差不多，不代表預測深度也準確。'),('說明 KITTI 比較 約一分鐘',f'我也重算了真實 KITTI 的歷史預測，使用相同的相機 Z 測距指標和距離區間。5 到 40 公尺的成功配對 MAE 為 {k["bins"]["5-40"]["mae_m"]:.2f} 公尺。兩批推論設定還沒有完全對齊，所以我把這張表定位為誤差量級比較。即使誤差都很大，也不能因此說 KITTI 一定是俯仰角造成的。'),('整合構想與結尾 約一分鐘','車道線模組回答的是目前偏了幾度，誤差曲線回答的是偏這幾度會差多少。接下來我會先核對俊翔組估的是道路坡度，還是相機相對路面的俯仰角。GEMO3D 這邊先用已知角度做幾何修正，包含地面約束或影像水平化，再測剩下的誤差。如果還有穩定規律，再研究補償層，目前沒有先決定一定用 SVD。')]
for title,txt in speech[:3]:doc.add_heading(title,2);p(txt)
p('這份講稿可配合前面的圖表講約五至六分鐘。數字先講重點，細節讓教授看圖，不需要一次念完所有表格。')
page('中文講稿與可能被問到的問題')
for title,txt in speech[3:]:doc.add_heading(title,2);p(txt)
doc.add_heading('教授可能追問',2)
p('問：可以補償了嗎？答：現在量到角度相關偏差，還要用獨立測試確認幾何修正或額外補償是否有效。')
p('問：角度是不是加到內參？答：比較精確是加入相機姿態與路面幾何。焦距與主點屬於內參，俯仰角屬於姿態；若做影像重映射，另需定義新相機內參。')
p('問：是不是 CARLA 轉 KITTI 出錯？答：上一批底部位置的轉換殘差小於一百萬分之一公尺，尚無公尺級底部轉換錯誤證據，但完整車體姿態與模型假設仍需分開檢查。')
p('問：三種車型都一樣嗎？答：此次重跑固定一種車型，不能推廣至三種車型。三車型會是後續泛化測試。')
page('驗證紀錄與可重現來源')
p('本次新一輪執行使用專用 CARLA 0.9.15-dirty，RPC 2012，先通過 0° 試跑與影像檢查，再執行其他四角度。各角度輸出保留原圖、KITTI 標註、模型水平假設資料、預測、pairs.csv 與 experiment_manifest.txt。')
p('深度曲線使用完整 GT 八角投影後的外框，以 2D IoU ≥ 0.3 與單目標 Car 預測配對。跨角度使用 manual_gap_m 對齊，核對世界位置差小於 0.02 公尺，再取共同成功位置。所有樣本及缺配對狀態均留在 CSV。')
p('真實 KITTI 使用相同類別與門檻，採一對一貪婪配對。相同相機 Z 分箱比較保留各組樣本數；不使用官方難度篩選，因此不冒稱 KITTI 官方基準分數。來源標註與預測以 SHA256 記錄。')
doc.add_heading('資料及腳本',2)
for t in ['CARLA 新資料：/home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1','新預測：/home/e114/eval_kitti/build/results/pitch_oncoming_20261129_v1','KITTI 歷史預測：/home/e114/eval_kitti/build/results/kitti/unknown_hwl/pred/data','成果目錄：results/pitch_meeting_20261129','重算腳本：build_pitch_evidence.py、compare_kitti_pitch.py、prepare_pitch_meeting_figures.py','報告腳本：build_pitch_meeting_report.py','核心接入點：GEMO3D/submodule/pipeline.py 與 visualization.py']:
 p(t)
doc.add_heading('方法參考',2)
p('OpenCV Camera Calibration and 3D Reconstruction：相機內參及姿態投影定義。https://legacy-docs.opencv.org/4.x/d9/d0c/group__calib3d.html')
p('OpenCV Basic concepts of the homography：純旋轉影像映射。https://legacy-docs.opencv.org/4.x/d9/dab/tutorial_homography.html')
p('KITTI 官方 Object Benchmark 與 Raw Data：標註、評估及標定資源。https://www.cvlibs.net/datasets/kitti/eval_object.php　https://www.cvlibs.net/datasets/kitti/raw_data.php')
for st in doc.styles:
 for border in list(st.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
for para in doc.paragraphs:
 for border in list(para._p.iter(qn('w:pBdr'))):border.getparent().remove(border)
doc.core_properties.title='GEMO3D 相機俯仰角與測距誤差';doc.core_properties.author='GEMO3D 研究紀錄'
doc.save(O/'GEMO3D_俯仰角實驗報告與講稿.docx')
(O/'中文講稿與名詞.md').write_text('# GEMO3D 俯仰角報告講稿\n\n'+'\n\n'.join('## '+a+'\n\n'+b for a,b in speech)+'\n\nOncoming＝對向接近。Overtake＝超車；本研究舊場景是同向相鄰車道固定位置取樣。Pitch＝上下俯仰，Yaw＝左右朝向，GT＝真值，Bias＝帶正負偏差，MAE＝平均絕對誤差，RMSE＝均方根誤差。\n')
print('report written',newn)
