import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';
const outputDir=path.dirname(fileURLToPath(import.meta.url));
const d=JSON.parse(await fs.readFile(path.join(outputDir,'xlsx_data.json'),'utf8'));
function configure(w,s,rows,title,widths){
 const n=rows.length,m=rows[0].length;
 const area=s.getRangeByIndexes(4,1,n,m);
 area.values=rows;area.format.font={name:'Helvetica Neue',size:10,color:'#233B50'};
 area.format.verticalAlignment='center';area.format.wrapText=true;area.format.rowHeight=30;
 s.getRange('A:A').format.columnWidth=2.83203125;
 for(let i=0;i<m;i++)s.getRangeByIndexes(4,i+1,n,1).format.columnWidth=widths[i]??17;
 s.getRange('B2').values=[[title]];s.getRange('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};
 s.getRangeByIndexes(1,1,1,m).format.borders={bottom:{style:'thin',color:'#336B87'}};
 s.getRange('B3').values=[[s.name]];s.getRange('B3').format.font={name:'Helvetica Neue',size:10,italic:true,color:'#233B50'};
 s.getRange('A5').values=[['x']];s.getRange('A5').format.font={name:'Helvetica Neue',size:10,color:'#A5AFB5'};
 const h=s.getRangeByIndexes(4,1,1,m);h.format.fill='#DCE8F3';h.format.font={name:'Helvetica Neue',size:10,bold:true,color:'#233B50'};h.format.horizontalAlignment='center';h.format.rowHeight=30;
 for(let i=1;i<n;i++){let max=1;for(let j=0;j<m;j++)max=Math.max(max,Math.ceil(String(rows[i][j]??'').length/Math.max(6,(widths[j]??17)*1.1)));s.getRangeByIndexes(i+4,1,1,m).format.rowHeight=Math.max(14,Math.min(90,max*13+6));}
 s.showGridLines=false;s.freezePanes.freezeRows(5);s.printLayout={...s.printLayout,orientation:'landscape',fitToPage:true,fitToWidth:1,fitToHeight:0};
}
for(const [key,title,name,widths] of [
 ['lit','Registro de literatura: 66 candidatos','04_Matriz_Literatura.xlsx',[10,26,10,55,31,22,39,27,20,20,25,15,15,15,15,24,60,55,45,64]],
 ['gaps','Clasificación multicriterio de 15 brechas','05_Matriz_Brechas_Cientificas.xlsx',[9,42,22,32,55,53,55,15,15,15,15,18,15,17,14,14,15,16,16]]
]){
 const w=Workbook.create({defaultFont:'Helvetica Neue'});const s=w.worksheets.add(key==='lit'?'Literatura':'Brechas');
 configure(w,s,d[key],title,widths);
 if(key==='gaps'){
   const a=w.worksheets.add('Pesos');
   a.getRange('B2').values=[['Ponderaciones ajustables (%)']];a.getRange('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};a.getRange('B3').values=[['Pesos']];a.getRange('B2:J2').format.borders={bottom:{style:'thin',color:'#336B87'}};a.getRange('B5:J5').values=[d.gaps[0].slice(7,16)];a.getRange('B6:J6').values=[[20,15,15,10,10,10,10,5,5]];a.getRange('B5:J5').format.fill='#DCE8F3';a.getRange('B5:J5').format.wrapText=true;a.getRange('B5:J5').format.rowHeight=28;a.getRange('B5:J6').format.columnWidth=18;a.getRange('B5:J6').format.font={name:'Helvetica Neue',size:10,color:'#233B50'};a.getRange('B6:J6').format.fill='#FFF0D4';a.getRange('A:A').format.columnWidth=2.83203125;a.showGridLines=false;a.getRange('B8').values=[['Suma de pesos']];a.getRange('C8').formulas=[['=SUM(B6:J6)']];a.getRange('B9').values=[['Mantenga la suma de pesos en 100. Las columnas de sensibilidad corresponden al escenario original.']];
   for(let i=6;i<=20;i++)s.getRange('R'+i).formulas=[['=SUMPRODUCT(I'+i+':Q'+i+',Pesos!$B$6:$J$6)/10']];
   s.getRange('I6:Q20').format.fill='#FFF0D4';s.getRange('R6:R20').setNumberFormat('0.0');s.getRange('R6:R20').format.horizontalAlignment='right';
 }
 w.recalculate();console.log(key,(await w.inspect({kind:'table',range:key==='lit'?'Literatura!B5:F8':'Brechas!I5:T9',include:'values,formulas',tableMaxRows:5,tableMaxCols:12})).ndjson);
 const out=await SpreadsheetFile.exportXlsx(w);await out.save(outputDir+'/'+name);
 try{const preview=await w.render({sheetName:s.name,range:key==='lit'?'A1:F9':'A1:H9',scale:1});await fs.writeFile(path.join(outputDir,key+'_preview.png'),new Uint8Array(await preview.arrayBuffer()));}catch(e){console.log('preview:',String(e))}
}
