"use strict";
(() => {
  const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
  const ns="http://www.w3.org/2000/svg";
  const s=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=String(text);return n;};
  const colors={blue:"#2563eb",light:"#dbeafe",teal:"#0d9488",green:"#ccfbf1",amber:"#d97706",yellow:"#fef3c7",grey:"#94a3b8",purple:"#7c3aed"};
  const svg=(height,label)=>s("svg",{viewBox:"0 0 340 "+height,role:"img","aria-label":label,"data-sql-visual":""});
  const txt=(x,y,value,extra={})=>s("text",{x,y,"font-size":11,"text-anchor":"middle",fill:"currentColor",...extra},value);
  const box=(x,y,w,h,value,fill=colors.light,stroke=colors.blue)=>[s("rect",{x,y,width:w,height:h,rx:5,fill,stroke}),txt(x+w/2,y+h/2+4,value,{fill:"#17233b"})];
  const line=(x1,y1,x2,y2,stroke=colors.grey,extra={})=>s("line",{x1,y1,x2,y2,stroke,"stroke-width":1.6,...extra});
  function joined(d){
    const v=svg(216,"Client and order connections; unmatched client "+(d.rows.length===6?"retained":"excluded"));
    v.append(txt(66,16,"Clients",{"font-weight":700}),txt(275,16,"Orders",{"font-weight":700}));
    for(const [a,b] of [[0,0],[0,1],[1,2],[2,3],[2,4]])v.append(s("path",{d:"M115 "+(48+a*42)+" C160 "+(48+a*42)+",180 "+(43+b*33)+",225 "+(43+b*33),fill:"none",stroke:colors.blue,"stroke-width":1.6}));
    for(let i=0;i<4;i++){const group=s("g",{opacity:i===3&&d.rows.length===5?.4:1});group.append(...box(17,34+i*42,98,28,"Client "+(i+1),i===3?colors.yellow:colors.light,i===3?colors.amber:colors.blue));v.append(group);}
    for(let i=0;i<5;i++)v.append(...box(225,30+i*33,98,26,"Order "+(i+1),colors.green,colors.teal));
    if(d.rows.length===6){v.append(line(115,174,164,174,colors.amber,{"stroke-dasharray":"4 3"}),...box(164,161,50,26,"NULL",colors.yellow,colors.amber));}
    return v;
  }
  function bars(rows,labels,max,heading){
    const v=svg(40+rows.length*34,heading);
    rows.forEach((n,i)=>{const y=8+i*34;v.append(txt(64,y+16,labels[i]),s("rect",{x:126,y,width:160,height:24,rx:4,fill:colors.grey,opacity:.18}),s("rect",{x:126,y,width:Math.max(0,160*n/max),height:24,rx:4,fill:colors.blue}),txt(310,y+16,n));});return v;
  }
  function tiles(values,label,selected=()=>true){
    const v=svg(90,label),width=Math.min(68,300/values.length);
    values.forEach((value,i)=>{const x=(340-values.length*width)/2+i*width;v.append(...box(x+3,17,width-6,38,value===null?"NULL":value,value===null?colors.yellow:selected(i)?colors.light:"#e2e8f0",value===null?colors.amber:selected(i)?colors.blue:colors.grey),txt(x+width/2,71,"Row "+(i+1)));});return v;
  }
  function plot(d){
    const v=svg(195,"Running known amounts in rand");
    for(const n of [0,200,400,600]){let y=158-n*.20;v.append(line(43,y,323,y,colors.grey,{opacity:.25}),txt(35,y+4,n,{"text-anchor":"end","font-size":10}));}
    v.append(s("path",{d:"M43 18V158H323",stroke:"currentColor",fill:"none"}));
    const coords=d.rows.map((r,i)=>[65+i*76,158-r[2]*.20]);
    v.append(s("polyline",{points:coords.map(p=>p.join(",")).join(" "),stroke:colors.blue,"stroke-width":2.5,fill:"none"}));
    coords.forEach(([x,y],i)=>{v.append(s("circle",{cx:x,cy:y,r:4,fill:colors.blue}),txt(x,y-9,"R"+d.rows[i][2]),txt(x,174,"Order "+d.rows[i][0],{"font-size":10}));});return v;
  }
  function meanPlot(d){
    const v=svg(180,"Paid amounts and computed mean"),mean=d.rows[0][0],values=[100,200,300,mean===150?0:null];
    for(const n of [0,100,200,300]){let y=145-n*.38;v.append(line(38,y,322,y,colors.grey,{opacity:.22}),txt(30,y+4,n,{"text-anchor":"end","font-size":10}));}
    values.forEach((n,i)=>{let x=52+i*66;if(n===null||n===0){v.append(...box(x,116,42,29,n===null?"NULL":"0",colors.yellow,colors.amber));}else{v.append(s("rect",{x,y:145-n*.38,width:42,height:n*.38,rx:3,fill:colors.blue,opacity:.7}),txt(x+21,138-n*.38,n));}});
    v.append(line(38,145-mean*.38,322,145-mean*.38,"#dc2626",{"stroke-dasharray":"5 4","stroke-width":2}),txt(170,169,"Mean = R"+mean));return v;
  }
  function cutoff(d){
    const v=svg(163,"Day-one prediction cutoff and known daily amounts"),future=d.rows.length>1;
    v.append(s("rect",{x:15,y:15,width:100,height:120,rx:5,fill:"#16a34a",opacity:.10}),s("rect",{x:115,y:15,width:210,height:120,rx:5,fill:"#dc2626",opacity:.07}),line(40,103,300,103),line(115,9,115,140,colors.amber,{"stroke-dasharray":"5 3"}));
    [100,250,300].forEach((n,i)=>{let x=65+i*100,h=n*.20;v.append(s("rect",{x:x-24,y:103-h,width:48,height:h,rx:4,fill:i===0?"#16a34a":future?"#dc2626":colors.grey,opacity:.75}),txt(x,95-h,"R"+n),txt(x,119,"Day "+(i+1)));});
    v.append(txt(115,153,"Prediction time"));return v;
  }
  function visual(id,d){
    switch(id){
      case "grain":return tiles(d.rows.map(r=>r[0]),"Returned client IDs at selected grain");
      case "filter":return tiles(d.rows.map(r=>r[1]),"Paid amounts, NULL denotes unknown");
      case "join":return joined(d);
      case "count":case "extract":return bars(d.rows.map(r=>r[1]),d.rows.map(r=>"Client "+r[0]),2,"Number of matched orders per client");
      case "cte":{const v=svg(108,"Revenue qualification at R300");[1,3].forEach((id,i)=>{let y=12+i*36;v.append(txt(60,y+16,"Client "+id),s("rect",{x:120,y,width:170,height:24,rx:4,fill:d.rows.length?colors.blue:colors.grey}),txt(310,y+16,"300"));});v.append(txt(170,100,d.rows.length+" qualifying clients"));return v;}
      case "exists":{const v=svg(100,"Selected clients with or without paid orders");[1,2,3,4].forEach((n,i)=>{let x=6+i*83,selected=d.rows.some(r=>r[0]===n);v.append(...box(x,14,78,34,"Client "+n,selected?colors.green:"#e2e8f0",selected?colors.teal:colors.grey),txt(x+39,66,[1,3].includes(n)?"Paid":n===2?"Pending":"No orders"),txt(x+39,84,selected?"Selected":"Excluded",{"font-size":10}));});return v;}
      case "rank":{const v=svg(94,"Equal revenue and selected ranks");d.rows.forEach((r,i)=>{v.append(...box(8,8+i*38,82,28,r[0]),...box(110,8+i*38,105,28,"R"+r[1]),...box(232,8+i*38,100,28,"Rank "+r[2],colors.green,colors.teal));});return v;}
      case "running":return plot(d);
      case "null":{const [n,known,missing]=d.rows[0],v=svg(111,"Known and missing observations");for(let i=0;i<n;i++)v.append(...box(8+i*65,12,60,32,i<known?"Known":"NULL",i<known?colors.light:colors.yellow,i<known?colors.blue:colors.amber));v.append(s("rect",{x:12,y:58,width:316*known/n,height:22,rx:3,fill:colors.blue}),s("rect",{x:12+316*known/n,y:58,width:316*missing/n,height:22,rx:3,fill:colors.amber}),txt(170,101,100*missing/n+"% missing"));return v;}
      case "mean":return meanPlot(d);
      case "cutoff":return cutoff(d);
      default:throw Error("Unknown SQL visual "+id);
    }
  }
  for(const root of document.querySelectorAll("[data-ds101-sql]")){
    const data=JSON.parse(document.getElementById(root.dataset.ds101Sql).textContent);
    const label=el("label","Query scenario "),select=el("select"),code=el("pre"),art=el("div"),output=el("div"),note=el("p");
    note.setAttribute("role","status");note.className="ds101-result";output.className="ds101-visual";art.className="ds101-visual ds101-sql-art";
    data.choices.forEach((item,i)=>{const option=el("option",item.label);option.value=i;select.append(option);});
    label.append(select);root.append(label,art,code,output,note);
    const draw=()=>{
      const d=data.choices[Number(select.value)],table=el("table"),head=el("thead"),body=el("tbody"),tr=el("tr");
      art.replaceChildren(visual(data.id,d));code.textContent=d.sql+";";d.columns.forEach(c=>{const h=el("th",c);h.scope="col";tr.append(h);});head.append(tr);
      for(const row of d.rows){const r=el("tr");row.forEach(v=>r.append(el("td",v===null?"NULL":v)));body.append(r);}
      table.append(head,body);output.replaceChildren(table);note.textContent=d.rows.length+" result rows · "+d.explanation;
    };
    select.addEventListener("change",draw);draw();
  }
})();
