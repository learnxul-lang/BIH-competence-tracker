"use strict";
(() => {
  const round=(x,n=3)=>Number(x.toFixed(n));
  const mul=(a,b)=>a.map(row=>b[0].map((_,j)=>row.reduce((s,v,i)=>s+v*b[i][j],0)));
  const square=[[-1,-1],[1,-1],[1,1],[-1,1]];
  const pts=[[-2,-1],[-1,-2],[1,2],[2,1]];
  const image=[[8,8,0,0],[8,8,0,0],[0,0,2,2],[0,0,2,2]];
  const customers=(initial,t)=>60+(initial-60)*.5**t;
  function model(id,v){
    switch(id){
      case "distance":return {rows:[["Straight-line distance (km)",round(Math.hypot(v.x,v.y),2)]],point:[v.x,v.y],note:"Local planar distance; actual road travel may be longer."};
      case "recommend":{
        const a=[v.action,v.comedy],movies=[["Action Adventure",5,1],["Comedy Night",1,5],["Action Comedy",4,4]];
        const scored=movies.map(([name,x,y])=>[name,(a[0]*x+a[1]*y)/(Math.hypot(...a)*Math.hypot(x,y))]).sort((a,b)=>b[1]-a[1]);
        return {rows:scored.map(([name,s])=>[name,round(s)]),point:a,movies,scored,note:"Cosine scores compare direction, not probability."};
      }
      case "revenue":{
        const p=[150,v.price,450],r=mul([[12,8,5],[6,10,4]],p.map(x=>[x])).flat();
        return {rows:[["Store A revenue (R)",r[0]],["Store B revenue (R)",r[1]],["Combined revenue (R)",r[0]+r[1]]],r,note:"Quantity matrix times price vector; revenue is not profit."};
      }
      case "materials":{
        const r=mul([[v.tables,v.chairs],[15,5]],[[2,1,0],[1,0,3]]);
        return {rows:[["Factory A · wood / frames / screws",r[0].join(" / ")],["Factory B · wood / frames / screws",r[1].join(" / ")]],r,note:"The columns have different units; do not add them together."};
      }
      case "transform":{
        const t=v.angle*Math.PI/180,c=Math.cos(t),s=Math.sin(t);
        const A=v.mode==="Rotation"?[[c,-s],[s,c]]:v.mode==="Scaling"?[[v.scale,0],[0,1]]:[[1,v.shear],[0,1]];
        const points=square.map(([x,y])=>[A[0][0]*x+A[0][1]*y,A[1][0]*x+A[1][1]*y]);
        return {rows:[["Matrix",A.map(row=>row.map(x=>round(x)).join(", ")).join(" / ")],["Area multiplier",round(Math.abs(A[0][0]*A[1][1]-A[0][1]*A[1][0]))]],points,note:"The dashed outline is the original; a raster image also needs resampling."};
      }
      case "factory":{
        const x=v.wood-v.slots,y=2*v.slots-v.wood,feasible=x>=0&&y>=0;
        return {rows:[["Tables",x],["Chairs",y],["Full resource use",feasible?"Feasible":"Infeasible"]],x,y,feasible,note:"Both resources must be fully used; this does not maximise profit."};
      }
      case "rank":{
        const dependent=v.mode==="Dependent",points=[[1,2],[2,4],[3,dependent?6:7]];
        return {rows:[["Features",2],["Rank",dependent?1:2]],points,note:dependent?"The second feature is twice the first.":"The final observation breaks exact proportionality."};
      }
      case "regression":{
        const slope=v.slope,b=10/3-2*slope,actual=[[1,2],[2,3],[3,5]],sse=actual.reduce((sum,[x,y])=>sum+(y-b-slope*x)**2,0);
        return {rows:[["Intercept",round(b)],["Slope",slope],["Squared residual sum",round(sse)],["Minimum SSE",round(1/6)]],b,slope,actual,note:"The intercept passes through the sample mean. The minimum occurs at slope 1.5."};
      }
      case "retention":{
        const active=customers(v.initial,v.month);
        return {rows:[["Expected active",round(active,1)],["Expected inactive",round(100-active,1)]],active,note:"Fixed rates approach 60 active and 40 inactive per 100 customers; not an actual forecast."};
      }
      case "pca":{
        const k=Number(v.k),reconstructed=k===1?pts.map(([x,y])=>[(x+y)/2,(x+y)/2]):pts;
        return {rows:[["Components",k],["Variance retained (%)",k===1?90:100]],reconstructed,note:"Retaining one component loses distinctions along the second direction."};
      }
      case "svd":{
        const k=Number(v.k),reconstructed=image.map(row=>row.map(x=>k===1&&x===2?0:x));
        return {rows:[["Retained rank",k],["Squared energy retained (%)",k===1?round(100*256/272,1):100]],reconstructed,note:"Rank one removes the smaller image region. Energy retention does not ensure defect retention."};
      }
      default:throw Error("Unknown linear algebra demonstration");
    }
  }
  if(typeof module!=="undefined"&&module.exports)module.exports={model};
  if(typeof document==="undefined")return;
  const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
  const svg=(tag,attrs,text)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(text!==undefined)n.textContent=String(text);return n;};
  const ink="#2563eb",teal="#0d9488",amber="#d97706",grey="#94a3b8";
  const label=(x,y,t,attrs={})=>svg("text",{x,y,"font-size":11,"text-anchor":"middle",fill:"currentColor",...attrs},t);
  const line=(x1,y1,x2,y2,stroke=grey,attrs={})=>svg("line",{x1,y1,x2,y2,stroke,"stroke-width":1.5,...attrs});
  const dot=(x,y,fill=teal,r=4)=>svg("circle",{cx:x,cy:y,r,fill});
  const make=(h,title)=>svg("svg",{viewBox:"0 0 340 "+h,role:"img","aria-label":title,"data-linear-visual":""});
  function axes(root,xmin,xmax,ymin,ymax,{stepX=1,stepY=1,unit=1,left=42,bottom=220}={}){
    const X=x=>left+(x-xmin)*unit,Y=y=>bottom-(y-ymin)*unit;
    for(let x=xmin;x<=xmax+1e-9;x+=stepX){root.append(line(X(x),Y(ymin),X(x),Y(ymax),grey,{opacity:.22}),label(X(x),Y(ymin)+15,round(x),{"font-size":9}));}
    for(let y=ymin;y<=ymax+1e-9;y+=stepY){root.append(line(X(xmin),Y(y),X(xmax),Y(y),grey,{opacity:.22}),label(X(xmin)-7,Y(y)+3,round(y),{"font-size":9,"text-anchor":"end"}));}
    root.append(line(X(xmin),Y(ymin),X(xmax),Y(ymin),"currentColor"),line(X(xmin),Y(ymin),X(xmin),Y(ymax),"currentColor"));
    if(xmin<0&&xmax>0)root.append(line(X(0),Y(ymin),X(0),Y(ymax),"currentColor",{opacity:.4}));
    if(ymin<0&&ymax>0)root.append(line(X(xmin),Y(0),X(xmax),Y(0),"currentColor",{opacity:.4}));
    return {X,Y};
  }
  function bars(rows,title,max=null){
    const root=make(rows.length*48+8,title),top=max||Math.max(1,...rows.map(r=>r[1]));
    rows.forEach(([name,value],i)=>{const y=12+i*48;root.append(label(8,y,name,{"text-anchor":"start"}),label(331,y,round(value),{"text-anchor":"end"}),svg("rect",{x:8,y:y+7,width:323,height:15,rx:4,fill:grey,opacity:.22}),svg("rect",{x:8,y:y+7,width:323*value/top,height:15,rx:4,fill:i%2?teal:ink}));});return root;
  }
  function matrixCards(rows,title){
    const root=make(120,title);rows.forEach((r,i)=>{root.append(label(8,22+i*55,"Factory "+(i?"B":"A"),{"text-anchor":"start"}));r.forEach((v,j)=>{root.append(svg("rect",{x:89+j*81,y:5+i*55,width:74,height:43,rx:5,fill:"#dbeafe",stroke:ink}),label(126+j*81,22+i*55,v,{fill:"#17233b","font-weight":700}),label(126+j*81,39+i*55,["Wood","Frames","Screws"][j],{fill:"#17233b","font-size":9}));});});return root;
  }
  function visual(id,v,r,title){
    if(id==="revenue")return bars([["Store A (R)",r.r[0]],["Store B (R)",r.r[1]]],title);
    if(id==="materials")return matrixCards(r.r,title);
    if(id==="distance"||id==="recommend"){
      const root=make(265,title),{X,Y}=axes(root,0,6,0,5,{unit:39,left:45,bottom:225});
      if(id==="distance"){
        root.append(line(X(0),Y(0),X(v.x),Y(0),grey,{"stroke-dasharray":"4 3"}),line(X(v.x),Y(0),X(v.x),Y(v.y),grey,{"stroke-dasharray":"4 3"}),line(X(0),Y(0),X(v.x),Y(v.y),ink,{"stroke-width":3}),dot(X(v.x),Y(v.y)),label(X(v.x),Y(v.y)-8,"Customer"),label(172,261,"East (km) · North (km)"));
      }else{
        r.movies.forEach(([,x,y],i)=>root.append(line(X(0),Y(0),X(x),Y(y),[ink,"#8b5cf6",teal][i],{"stroke-width":2.5}),dot(X(x),Y(y),[ink,"#8b5cf6",teal][i])));
        root.append(line(X(0),Y(0),X(v.action),Y(v.comedy),amber,{"stroke-width":3,"stroke-dasharray":"5 3"}),dot(X(v.action),Y(v.comedy),amber,6),label(170,261,"Action (x) · Comedy (y) · dashed = user"));
      }return root;
    }
    if(id==="transform"||id==="pca"){
      const root=make(275,title),{X,Y}=axes(root,-3,3,-3,3,{unit:35,left:60,bottom:238}),poly=(p,fill,stroke,dash)=>svg("polygon",{points:p.map(([x,y])=>X(x)+","+Y(y)).join(" "),fill,stroke,"fill-opacity":.16,"stroke-width":2,"stroke-dasharray":dash||""});
      if(id==="transform"){root.append(poly(square,grey,grey,"5 3"),poly(r.points,ink,ink));r.points.forEach(([x,y])=>root.append(dot(X(x),Y(y),ink)));root.append(label(170,272,"Original dashed · transformed blue"));}
      else{root.append(line(X(-3),Y(-3),X(3),Y(3),ink,{"stroke-width":2}),line(X(-3),Y(3),X(3),Y(-3),amber,{"stroke-dasharray":"5 3"}));pts.forEach(([x,y],i)=>{const [a,b]=r.reconstructed[i];root.append(dot(X(x),Y(y),grey,5),line(X(x),Y(y),X(a),Y(b),amber,{"stroke-dasharray":"3 2"}),dot(X(a),Y(b),teal,5));});root.append(label(170,272,"Grey: original · green: reconstructed"));}
      return root;
    }
    if(id==="factory"){
      const root=make(255,title),{X,Y}=axes(root,0,140,0,140,{unit:1.35,left:53,bottom:218,stepX:20,stepY:20});
      root.append(line(X(0),Y(v.wood),X(v.wood/2),Y(0),ink,{"stroke-width":2.5}),line(X(0),Y(v.slots),X(v.slots),Y(0),teal,{"stroke-width":2.5}));if(r.feasible)root.append(dot(X(r.x),Y(r.y),amber,6));
      root.append(label(170,252,"Tables (x) · Chairs (y) · full-use constraints"));return root;
    }
    if(id==="rank"){
      const root=make(270,title),{X,Y}=axes(root,0,4,0,8,{unit:27,left:92,bottom:238,stepY:2});
      root.append(line(X(0),Y(0),X(4),Y(8),grey,{"stroke-dasharray":"4 3"}));r.points.forEach(([x,y],i)=>root.append(dot(X(x),Y(y),i===2?amber:ink,5)));root.append(label(170,266,"Feature 1 (x) · Feature 2 (y)"));return root;
    }
    if(id==="regression"){
      const root=make(270,title),{X,Y}=axes(root,0,4,-3,8,{unit:20,left:100,bottom:240});
      root.append(line(X(0),Y(r.b),X(4),Y(r.b+4*r.slope),ink,{"stroke-width":2.5}));r.actual.forEach(([x,y])=>root.append(line(X(x),Y(y),X(x),Y(r.b+r.slope*x),amber,{"stroke-dasharray":"4 3","stroke-width":2}),dot(X(x),Y(y))));root.append(label(170,267,"Advertising (R1000) · Sales (R10000)"));return root;
    }
    if(id==="retention"){
      const root=make(240,title),X=t=>40+22.5*t,Y=a=>200-1.8*a;
      for(let i=0;i<=100;i+=20)root.append(line(40,Y(i),310,Y(i),grey,{opacity:.22}),label(32,Y(i)+3,i,{"text-anchor":"end","font-size":9}));
      for(const active of [true,false])root.append(svg("polyline",{points:Array.from({length:13},(_,t)=>X(t)+","+Y(active?customers(v.initial,t):100-customers(v.initial,t))).join(" "),fill:"none",stroke:active?ink:amber,"stroke-width":2.6}));
      root.append(line(X(v.month),20,X(v.month),200,grey,{"stroke-dasharray":"4 3"}),dot(X(v.month),Y(r.active),ink),dot(X(v.month),Y(100-r.active),amber));
      [0,3,6,9,12].forEach(t=>root.append(label(X(t),215,t)));root.append(label(170,237,"Months · blue active · amber inactive"));return root;
    }
    if(id==="svd"){
      const root=make(164,title);
      [image,r.reconstructed].forEach((matrix,p)=>{matrix.forEach((row,i)=>row.forEach((value,j)=>{const g=Math.round(value/8*255);root.append(svg("rect",{x:20+176*p+j*31,y:8+i*31,width:30,height:30,fill:"rgb("+g+","+g+","+g+")",stroke:grey,"stroke-width":.5}));}));root.append(label(82+176*p,151,p?"Reconstruction":"Original"));});return root;
    }
  }
  for(const root of document.querySelectorAll("[data-ds101-linear]")){
    const config=JSON.parse(document.getElementById(root.dataset.ds101Linear).textContent),values={},controls=el("div"),art=el("div"),table=el("table"),body=el("tbody"),note=el("p"),reset=el("button","Reset");
    controls.className="ds101-linear-controls";art.className="ds101-visual";note.setAttribute("role","status");reset.type="button";table.append(body);
    const inputs=config.controls.map(c=>{
      values[c.key]=c.value;const wrap=el("label"),name=el("span",c.label),output=el("output",c.value),input=el(c.options?"select":"input");
      if(c.options)c.options.forEach(v=>{const option=el("option",v);option.value=v;input.append(option);});else{input.type="range";input.min=c.min;input.max=c.max;input.step=c.step;}
      input.value=c.value;wrap.append(name,output,input);controls.append(wrap);
      input.addEventListener(c.options?"change":"input",()=>{values[c.key]=c.options?input.value:Number(input.value);output.textContent=values[c.key];draw();});
      return {c,wrap,input,output};
    });
    function draw(){
      const r=model(config.id,values);
      if(config.id==="transform")inputs.forEach(({c,wrap})=>wrap.hidden=c.key!=="mode"&&c.key!==({Rotation:"angle",Scaling:"scale",Shearing:"shear"}[values.mode]));
      art.replaceChildren(visual(config.id,values,r,config.title));
      body.replaceChildren(...r.rows.map(([k,value])=>{const tr=el("tr"),th=el("th",k);th.scope="row";tr.append(th,el("td",value));return tr;}));
      note.textContent=r.note;
    }
    reset.addEventListener("click",()=>{inputs.forEach(({c,input,output})=>{values[c.key]=c.value;input.value=c.value;output.textContent=c.value;});draw();});
    root.append(controls,art,table,reset,note);draw();
  }
})();
