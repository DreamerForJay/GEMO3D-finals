import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
import {finalizePresentation} from '/home/e114/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations/container_tools/artifact_tool_utils.mjs';
const root='/home/e114/Desktop/GEMO3D-finals', data=root+'/results/pitch_meeting_20261129', work='/tmp/gemo_pitch_ppt_build';
const presentation=Presentation.create({slideSize:{width:1280,height:720}});
const font='Noto Sans CJK TC';
function text(s,t,x,y,w,h,size=28,bold=false,color='#17334A'){let a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=t;a.text.style={fontSize:size,typeface:font,bold,color,autoFit:'none',insets:0};return a;}
function slide(title,note){let s=presentation.slides.add();s.background.fill='#FFFFFF';text(s,title,60,35,1160,78,38,true);s.speakerNotes.text=note+'\n\n來源：GEMO3D-finals/results/pitch_meeting_20261129（2026-11-29），內容commit 6c20f2a。';return s;}
async function img(s,file,x,y,w,h){let b=await fs.readFile(data+'/'+file);s.images.add({blob:b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),contentType:file.endsWith('.jpg')?'image/jpeg':'image/png',alt:file,fit:'contain',position:{left:x,top:y,width:w,height:h}});}
function table(s,vals,x,y,w,h,widths){let t=s.tables.add({rows:vals.length,columns:vals[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values:vals});for(let r=0;r<vals.length;r++)for(let c=0;c<vals[0].length;c++){let cell=t.getCell(r,c);cell.text.style={fontSize:24,typeface:font,color:'#17334A',bold:r===0,insets:12};cell.fill=r===0?'#E5EEF4':'#FFFFFF';}t.borders.assign({style:'solid',fill:'#C5D2DB',width:1});}
let s=slide('GEMO3D 相機俯仰角與測距誤差','老師，這次只處理上下俯仰，暫時不加入轉彎。我們完成五角度新資料與推論，並比較真實KITTI歷史預測。結果支持優先處理俯仰角，但尚未完成新的補償模型。');
text(s,'五角度重跑完成，下一步驗證幾何修正',60,135,1150,60,32);
text(s,'317 張',60,245,420,90,66,true,'#196A8C');text(s,'CARLA 新影像與推論',60,340,500,55,29);
text(s,'0.79 → 7.26 m',650,245,560,90,58,true,'#B13C45');text(s,'0° 與 +10° 的深度 MAE',650,340,560,55,29);
text(s,'同一對向場景、同一車型，五角度共同位置 n = 62\n包含實際影像、KITTI 比較、整合提案與中文備忘稿',60,465,1150,110,28);
text(s,'2026 年 11 月 29 日　會議成果',60,640,1100,35,20);
s=slide('只改相機俯仰角，其他條件固定','Oncoming是對向接近，看到車頭。正角度在CARLA代表鏡頭朝上，負值朝下。這是固定位置取樣，不能當作真實行車時間序列。本輪固定Dodge Charger，沒有完成三車型驗證。模型仍採水平相機假設，藉此量出姿態不匹配的影響。');
table(s,[['項目','設定'],['相機俯仰角','−10°、−5°、0°、+5°、+10°'],['車型與場景','Dodge Charger 2020，Town01 對向接近'],['距離與相機高度','約 5–40 m；安裝高度 1.65 m'],['影像與模型','1242 × 375；YOLO11l、EgoNet、既有 Sedan 補償'],['評估樣本','317 張影像；62 個五角度共同成功位置']],60,145,1160,430,[280,880]);
text(s,'模型沿用水平相機與固定地面高度，尚未加入新的 pitch 補償。',60,620,1160,60,25);
s=slide('仰角 +10° 的偏差會隨距離改變方向','橫軸是真實的水平前向距離，縱軸是預測減真值。正的代表估太遠，負的代表估太近。紅線在近距離可能高估，遠距離則低估，所以不能用全部加幾公尺的常數修正。需要先驗證已知角度幾何修正，再看剩餘偏差。');
await img(s,'distance_bias_zh.png',60,120,900,530);text(s,'正值：估太遠\n\n負值：估太近\n\n每條線一個角度',985,185,240,270,28);text(s,'曲線顯示規律，尚不等於補償已成功。',65,665,1140,32,22);
s=slide('同一位置，2D 框接近仍可能測距錯誤','這裡是五角度共同位置中最接近20公尺的一筆，不是挑各角度最好案例。綠虛線是真值投影外框，紅實線是模型2D框。GT是真值，Pred是預測，Bias是預測減真值。向上10度的預測約14.61公尺，真值20.01公尺。');
await img(s,'frame_2.jpg',60,125,1160,245);await img(s,'frame_4.jpg',60,390,1160,245);text(s,'上：0° 水平基準　　下：+10° 向上仰　　綠虛線 GT／紅實線預測',60,660,1160,35,23);
s=slide('相同距離區間的誤差量級比較','這張表統一使用相機光軸Z，和前面水平前向深度不同。所有組使用Car類別及2D IoU至少0.3配對，每格是MAE及樣本數。KITTI是3769張歷史unknown_hwl預測，並非本輪重跑，兩批推論設定還沒有完全對齊，不能把差異直接歸因俯仰角。');
table(s,[['真值距離','CARLA 0°','CARLA +10°','真實 KITTI'],['5–10 m','0.96 / 9','10.70 / 9','5.23 / 1460'],['10–20 m','1.14 / 18','2.73 / 18','7.48 / 3310'],['20–30 m','0.62 / 18','6.55 / 19','15.52 / 2833'],['30–40 m','0.61 / 18','9.86 / 17','22.90 / 2151']],60,150,1160,340,[260,280,300,320]);text(s,'每格為 MAE（公尺）／成功配對數\n相同 Car 類別與 2D IoU ≥ 0.3，統一為相機光軸 Z。',60,525,1160,100,26);text(s,'KITTI 使用歷史預測，推論設定未完全對齊，僅比較量級。',60,660,1160,35,22);
s=slide('KITTI 的誤差不能直接歸因於俯仰角','真實KITTI在5到40公尺的9754筆成功配對MAE是12.88公尺。改用IoU至少0.5時是11.72公尺，樣本9186筆。這不是官方KITTI AP，也沒有按遮擋、截斷、路面坡度或已知pitch分層。它回答誤差是否值得處理，不能證明成因。');
await img(s,'kitti_comparison_zh.png',60,120,940,510);text(s,'尚需對齊\n\n推論設定\n相機姿態\n遮擋與截斷\n車型與距離分布',1010,165,230,380,25);text(s,'5–40 m：KITTI MAE 12.88 m（n = 9754），為歷史預測的重新評估。',60,660,1160,36,22);
s=slide('先估角度，再驗證幾何修正後的誤差','車道線回答偏了幾度，曲線回答偏這幾度差多少。俊翔組原報告還待取得，不能假設他們輸出的是可直接使用的相機相對路面角度。現有pipeline的fixed_ground_y會優先採固定Y，不能只修改metadata就宣稱接入。另一方案是純旋轉影像水平化後重新偵測與推論，處理裁切及空白區，再轉回同一評估座標。來源：OpenCV https://legacy-docs.opencv.org/4.x/d9/dab/tutorial_homography.html');
await img(s,'integration_zh.png',50,130,1180,330);text(s,'介面需定義：角度正負、參考座標、信心值、時間戳\n先用已知 GT 角度測試，再替換成車道線估計角度。',60,485,1160,110,28);text(s,'俊翔組原報告待核對；目前是整合提案，尚未完成補償。',60,655,1160,40,23);
s=slide('報告時可以這樣解釋英文名詞','Pitch是上下俯仰，Yaw是車輛左右朝向。Oncoming是對向接近。Overtake通常翻成超車，但我們舊場景其實是同向相鄰車道的固定位置取樣，沒有完整換道動作。MAE把誤差取絕對值再平均，Bias保留正負，兩者不能混用。');
table(s,[['名詞','中文','本研究的意思'],['Pitch / Yaw','俯仰角／朝向角','鏡頭上下偏轉／車輛左右朝向'],['Oncoming','對向接近','目標車車頭朝向鏡頭'],['Overtake','超車','舊場景為同向相鄰車道固定位置取樣'],['GT / Pred','真值／預測','參考標註／模型輸出'],['Bias / MAE','帶正負偏差／平均絕對誤差','預測減真值／誤差取絕對值後平均']],60,140,1160,440,[250,320,590]);text(s,'有曲線規律後才評估補償形式，尚未決定一定使用 SVD（奇異值分解）。',60,625,1160,65,24);
s=slide('下一步以獨立資料確認修正是否有效','老師，這次已完成新一輪角度誤差量測，以及KITTI誤差量級比較。接下來先核對俊翔報告的線型與角度定義，用已知角度驗證修正，再接上估角度。若修正後仍有穩定偏差，再評估殘差補償。補償查表只能使用預測距離，不能以真值距離作為推論輸入。三車型和真實KITTI同設定驗證尚未完成。');
text(s,'已完成',60,150,420,55,32,true,'#196A8C');text(s,'五角度新影像與推論\n距離與帶正負誤差曲線\n真實 KITTI 分距離比較\n中文報告、名詞與講稿',60,225,530,280,30);
text(s,'仍待完成',690,150,510,55,32,true,'#B13C45');text(s,'俊翔組原報告核對\n已知角度與估計角度修正\n三車型與獨立場景測試\n同設定 KITTI 驗證',690,225,530,280,30);text(s,'先驗證幾何修正；剩餘偏差穩定時，再評估新增補償層。',60,600,1160,65,29,true);
await fs.mkdir(work+'/previews',{recursive:true});await fs.mkdir(work+'/output',{recursive:true});
for(let i=0;i<presentation.slides.items.length;i++){let b=await presentation.export({slide:presentation.slides.items[i],format:'png',scale:1});await fs.writeFile(work+'/previews/'+(i+1)+'.png',new Uint8Array(await b.arrayBuffer()));}
await (await PresentationFile.exportPptx(presentation)).save(work+'/candidate.pptx');
const result=await finalizePresentation({workspaceDir:work,candidatePath:work+'/candidate.pptx',finalPath:work+'/output/GEMO3D_Pitch_Meeting_20261129.pptx',pythonExecutable:'/home/e114/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',integrityValidatorPath:'/home/e114/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:'/home/e114/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit'],requiredNativeTableOwnerSlides:[],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:work+'/validation.json'});console.log(JSON.stringify(result));
