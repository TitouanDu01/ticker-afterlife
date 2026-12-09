// Edit the existing saved deck with its original slide IDs and visual palette.
export async function authorNarrative({presentation, input}) {
  const cream = '#F2F0E7', dark = '#142F27', lime = '#C5EB5B', muted = '#BAC9C0', sage = '#507767', amber = '#F4BF83';
  function text(slide, name, value, left, top, width, height, size, color, bold = false) {
    const shape = slide.shapes.add({geometry:'textbox', name,
      position:{left,top,width,height}, fill:'none', line:{fill:'none',width:0}});
    shape.text = value;
    shape.text.style = {fontFamily:'Arial',fontSize:size,color,bold};
    return shape;
  }
  for (const index of input.slidesToUpdate) {
    const slide = presentation.slides.getItem(index);
    const old = slide.toSnapshot();
    slide.shapes.deleteAll();
    for (const obj of [...old.tables, ...old.charts]) presentation.delete(obj.aid);
    slide.speakerNotes.text = `CORE SPEECH ${index+1} / approximately60seconds\n\n${input.content.slides[index].speech}\n\nSPEAKING CUES\n${input.content.slides[index].cue_words}\n\nSOURCES AND OPTIONAL QUESTIONS\n${input.content.slides[index].notes}`;
    if (index === 0) {
      // Reuse the already generated full-slide conceptual ticker-tape background.
      text(slide,'project','TICKER AFTERLIFE',64,40,1100,46,28,lime,true);
      text(slide,'story-title','Imagine your first stock model',60,112,1140,82,58,cream,true);
      text(slide,'story-subtitle','Strange results. A hidden identity problem.',64,207,1070,45,29,cream);
      text(slide,'continuity-label','ONE COMPANY',64,292,600,30,19,lime,true);
      text(slide,'continuity-symbols','FB   /   META',60,326,700,70,58,cream,true);
      text(slide,'continuity-date','Ticker changed on 9 June 2022',64,408,740,38,24,muted);
      text(slide,'reuse-label','ONE TICKER',64,477,200,30,19,lime,true);
      text(slide,'reuse-symbol','S',58,501,150,90,76,lime,true);
      text(slide,'reuse-companies','Sprint (2010)\nSentinelOne (2024)',200,508,570,84,29,cream,true);
      text(slide,'utility','A silent error before training',64,623,1050,44,31,cream,true);
      text(slide,'presenter','Simon   /   Machine Learning for Finance',64,679,1100,26,17,muted);
    } else if (index === 1) {
      slide.background.fill = cream;
      text(slide,'project-title','Ticker Afterlife',62,44,1150,80,57,dark,true);
      text(slide,'question','Who used this ticker, on this date?',64,134,1140,52,32,sage);
      text(slide,'scope-count','20,508',59,218,490,115,92,dark,true);
      text(slide,'scope-unit','historical issuer IDs',64,337,490,46,30,dark,true);
      text(slide,'scope-venues','NASDAQ + NYSE',64,417,490,42,28,sage,true);
      text(slide,'scope-types','Stocks and ADRs\nIncluding delisted issuers',64,470,490,85,25,sage);
      text(slide,'lookup-label','Your data keeps a dated issuer link',620,219,600,42,26,sage,true);
      const table = slide.tables.add({rows:3,columns:3,left:610,top:283,width:610,height:205,
        columnWidths:[95,205,310],values:[['Symbol','Date','Issuer'],['S','2010-06-01','Sprint'],['S','2024-06-01','SentinelOne']]});
      table.styleOptions = {headerRow:false,bandedRows:false};
      table.borders.assign({fill:'none',width:0});
      table.cells.block({row:0,column:0,rowCount:3,columnCount:3}).assign({
        fill:cream, textStyle:{fontFamily:'Arial',fontSize:28,color:dark,bold:true}, margins:{left:10,right:4,top:9,bottom:9}});
      table.cells.block({row:0,column:0,rowCount:1,columnCount:3}).assign({textStyle:{fontFamily:'Arial',fontSize:21,color:sage,bold:false}});
      text(slide,'source-flags','Source links + uncertainty flags',620,511,590,44,26,sage,true);
      text(slide,'model-utility','Identity checks before ML training',620,569,590,44,26,dark,true);
      text(slide,'access','Goal: a free, documented historical mapping',64,625,1150,42,27,dark,true);
      text(slide,'scope-note','14 November 2026 snapshot. Coverage remains incomplete. Free public-source release planned.',64,684,1150,24,16,sage);
    } else {
      slide.background.fill = dark;
      text(slide,'work-title','The work behind a simple lookup',62,44,1150,78,49,cream,true);
      text(slide,'sources-title','Scattered sources',64,157,540,44,32,lime,true);
      text(slide,'sources','SEC filings\nExchange notices\nArchived lists',64,216,550,123,28,cream);
      text(slide,'difficulty','Dates disagree. Records are missing.',64,374,550,47,26,cream,true);
      text(slide,'evidence','Each row keeps its evidence.',64,433,550,43,27,lime,true);
      text(slide,'updates','Daily workflow ready',64,529,550,39,26,cream,true);
      text(slide,'exports','CSV + Python package',64,572,550,39,25,cream);
      text(slide,'public-release','Public release planned',64,615,550,36,23,muted);
      text(slide,'ml-title',"ML: a ticker's second life",675,156,540,45,31,lime,true);
      text(slide,'ml-method','Logistic hazard model\nFirst return within about 24 months',675,215,540,69,23,cream);
      text(slide,'chart-population','49 observed identifier changes',675,303,540,36,23,muted);
      const chart = slide.charts.add('bar',{
        position:{left:663,top:341,width:550,height:195},categories:['Found','Missed'],
        series:[{name:'Known events',values:[7,42],fill:muted,points:[{idx:0,fill:lime},{idx:1,fill:'#819B90'}]}],
        barOptions:{direction:'column',grouping:'clustered',gapWidth:100},hasLegend:false,
        chartFill:'none',plotAreaFill:'none',chartLine:{fill:'none',width:0},plotAreaLine:{fill:'none',width:0},
        xAxis:{visible:true,textStyle:{typeface:'Arial',fontSize:22,fill:cream},line:{fill:'#83998F',width:1},majorGridlines:null},
        yAxis:{visible:true,min:0,max:50,majorUnit:25,numberFormatCode:'0',textStyle:{typeface:'Arial',fontSize:17,fill:muted},line:{fill:'none',width:0},majorGridlines:{fill:'#39584A',width:1}},
        dataLabels:{showValue:true,position:'outEnd',textStyle:{typeface:'Arial',fontSize:32,fill:cream,bold:true}}
      });
      text(slide,'false-alerts','189 priorities, 182 non-events',675,557,540,38,25,amber,true);
      text(slide,'decision','Prediction remains weak',675,604,540,39,27,cream,true);
      text(slide,'disclosure','AI assistance: research, code and design. Historical coverage and predictive results remain limited.',64,682,1160,27,17,muted);
    }
  }
  await presentation.render({slide:input.slidesToUpdate});
  return {slideCount:presentation.slides.items.length,updated:input.slidesToUpdate,
    slideIds:presentation.slides.items.map(s=>s.toSnapshot().aid)};
}
