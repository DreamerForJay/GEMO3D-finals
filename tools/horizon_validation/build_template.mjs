import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const out='/home/e114/Desktop/GEMO3D-horizon-validation/outputs/horizon_20261206';
await fs.mkdir(out,{recursive:true});
const w=Workbook.create(),s=w.worksheets.add('量測紀錄');
s.showGridLines=false;s.getRange('A1:L40').format.font={name:'Noto Sans CJK TC',size:11};
s.getRange('A1:L40').format.columnWidth=13;s.getRange('B1:B40').format.columnWidth=26;s.getRange('L1:L40').format.columnWidth=35;
s.getRange('A2').values=[['跨資料集俯仰角量測']];s.getRange('A2').format.font={bold:true,size:16};
s.getRange('A4:E4').values=[['資料組','有效筆數','平均角度 (°)','樣本標準差 (°)','平均 v/H']];
s.getRange('A5').values=[['CARLA']];s.getRange('A6').values=[['KITTI']];
for(const [row,start,end] of [[5,12,16],[6,17,26]]){
 s.getRange(`B${row}:E${row}`).formulas=[[`=COUNT(J${start}:J${end})`,`=IF(B${row}=0,"",AVERAGE(J${start}:J${end}))`,`=IF(B${row}<2,"",STDEV(J${start}:J${end}))`,`=IF(B${row}=0,"",AVERAGE(I${start}:I${end}))`]];
}
s.getRange('G4:H4').values=[['KITTI − CARLA (°)','絕對落差 (°)']];
s.getRange('G5:H5').formulas=[['=IF(OR(B5=0,B6=0),"",C6-C5)','=IF(G5="","",ABS(G5))']];
s.getRange('A8').values=[['黃色欄位填原始量測；K 填 1 才納入統計。空白不是 0°。每組保留指定列，不跨組排序。']];
s.getRange('A9').values=[['需確認道路平直、低 roll；此值為相機相對道路角度，尚非安裝角或因果證明。']];
s.getRange('A11:L11').values=[['資料組','影像檔名','W (px)','H (px)','fy (px)','cy (px)','v_h (px)','(v_h−cy)/fy','v_h/H','pitch (°)','納入 1/0','標定來源／排除原因']];
for(let r=12;r<=26;r++){
 s.getRange(`A${r}`).values=[[r<=16?'CARLA':'KITTI']];
 s.getRange(`H${r}:J${r}`).formulas=[[`=IF(OR(COUNT(C${r}:G${r})<5,K${r}<>1),"",IF(OR(C${r}<=0,D${r}<=0,E${r}<=0),"invalid",(G${r}-F${r})/E${r}))`,`=IF(H${r}="","",IF(ISNUMBER(H${r}),G${r}/D${r},"invalid"))`,`=IF(H${r}="","",IF(ISNUMBER(H${r}),DEGREES(ATAN(H${r})),"invalid"))`]];
}
s.getRange('B12:G26').format.fill='#FFF2CC';s.getRange('K12:L26').format.fill='#FFF2CC';
s.getRange('A11:L11').format={fill:'#203F59',font:{color:'#FFFFFF',bold:true},wrapText:true,rowHeight:36};
s.getRange('A4:E4').format={fill:'#E4ECF2',wrapText:true,rowHeight:34};s.getRange('G4:H4').format.wrapText=true;
s.getRange('A12:L26').format.rowHeight=25;s.getRange('E12:J26').setNumberFormat('0.000');s.getRange('C5:H6').setNumberFormat('0.000');
s.getRange('A28').values=[['來源：逐張原圖與 P2 標定；規格書公式，pitch 向上為正。請在 L 欄保留校正檔名。']];
s.getRange('A29').values=[['15 筆模板：CARLA 5 張、KITTI 10 張。標準差採 n−1；n=1 時不顯示標準差。']];
s.freezePanes.freezeRows(11);
// Change-input and blank-vs-zero tests, then restore blank template.
s.getRange('C12:G12').values=[[1242,375,721.5377,172.854,172.854]];s.getRange('K12').values=[[1]];
s.getRange('C13:G13').values=[[1242,375,721.5377,172.854,172.854+721.5377*Math.tan(Math.PI/180)]];s.getRange('K13').values=[[1]];
w.recalculate();const vals=s.getRange('B5:D5').values[0];
if(Math.abs(vals[1]-.5)>1e-8||Math.abs(vals[2]-Math.sqrt(.5))>1e-8)throw new Error(JSON.stringify(vals));
s.getRange('C12:G13').clear({applyTo:'contents'});s.getRange('K12:K13').clear({applyTo:'contents'});w.recalculate();
console.log((await w.inspect({kind:'table',range:'量測紀錄!A4:H6',include:'values,formulas',tableMaxRows:3,tableMaxCols:8})).ndjson);
console.log((await w.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!',options:{useRegex:true,maxResults:10}})).ndjson);
await (await SpreadsheetFile.exportXlsx(w)).save(out+'/俯仰角量測模板.xlsx');
const preview=await w.render({sheetName:'量測紀錄',range:'A1:L18',scale:1,format:'png'});
await fs.writeFile(out+'/preview.png',new Uint8Array(await preview.arrayBuffer()));
