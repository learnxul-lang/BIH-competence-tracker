"use strict";
(() => {
  const root = document.querySelector("[data-dn-lesson]");
  if (!root) return;
  // Only fixed teaching data and validated numeric stock quantities enter the diagrams.
  const esc = value => String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
  const attrs = obj => Object.entries(obj).map(([k,v]) => " "+k+'="'+esc(v)+'"').join("");
  const rect = (x,y,width,height,rx,fill,stroke,sw) => "<rect"+attrs({x,y,width,height,rx,fill,...(stroke?{stroke,"stroke-width":sw||1}:{})})+"/>";
  const txt = (x,y,value,size=13,fill="#334155",anchor="start",bold=false) => "<text"+attrs({x,y,"font-size":size,fill,"text-anchor":anchor,...(bold?{"font-weight":"bold"}:{})})+">"+esc(value)+"</text>";
  const path = (d,stroke,width=1,extra={}) => "<path"+attrs({d,stroke,"stroke-width":width,fill:"none",...extra})+"/>";
  const svg = (h,label,body) => '<svg viewBox="0 0 340 '+h+'" role="img" aria-label="'+esc(label)+'" xmlns="http://www.w3.org/2000/svg">'+body+"</svg>";
  const caption = v => '<div class="dn-caption">'+esc(v)+"</div>";
  const code = v => '<div class="dn-code">'+esc(v)+"</div>";
  const result = v => '<div class="dn-result">'+esc(v)+"</div>";
  const rule = '<hr class="dn-rule">';
  const panel = (html,cls="dn-panel") => '<div class="'+cls+'">'+html+"</div>";
  const output = (instruction,value,dark=true,label="Output") => panel(caption("Python instruction")+code(instruction)+rule+caption(label)+result(value),dark?"dn-console":"dn-panel");
  const button = (action,label,selected=null,extra="",disabled=false) => '<button type="button" class="dn-button '+extra+'" data-dn-action="'+esc(action)+'"'+(selected===null?"":' aria-pressed="'+selected+'"')+(disabled?" disabled":"")+">"+esc(label)+"</button>";
  const grid = (html,n=2) => '<div class="dn-grid '+(n===3?"dn-grid3":"")+'">'+html+"</div>";
  const segments = html => '<div class="dn-segments">'+html+"</div>";
  const choice = (action,emoji,label,selected,sub="") => '<button type="button" class="dn-choice" data-dn-action="'+esc(action)+'" aria-pressed="'+selected+'"><span class="dn-emoji">'+esc(emoji)+'</span><span>'+esc(label)+"</span>"+(sub?caption(sub):"")+"</button>";
  const set = (card,key,html) => { const el=card.querySelector("[data-dn-"+key+"]"); if(el)el.innerHTML=html; };
  const install = (name,render,action) => {
    const card=root.querySelector('[data-dn-sim="'+name+'"]');
    if(!card)return;
    const paint = () => render(card);
    card.addEventListener("click",event => {
      const target=event.target.closest("button[data-dn-action]");
      if(!target || !card.contains(target) || target.disabled)return;
      const key=target.dataset.dnAction;
      if(action) action(key,card);
      paint();
      const replacement=Array.from(card.querySelectorAll("button[data-dn-action]")).find(b=>b.dataset.dnAction===key);
      if(replacement && !replacement.disabled && !target.isConnected)replacement.focus({preventScroll:true});
      else if(!target.isConnected)card.querySelector("button:not(:disabled)")?.focus({preventScroll:true});
    });
    paint();
  };
  // 01 — School locker.
  const lockerData=[["books","Mathematics textbook","📘"],["stationery","Pencil","✏️"],["food","Sandwich","🥪"],["drink","Water bottle","🧴"]];
  let locker="books";
  install("locker",card=>{
    let art=rect(38,5,264,267,12,"#607d9b")+rect(48,15,244,247,6,"#dbe6ef");
    lockerData.forEach(([key,value,emoji],i)=>{
      const x=57+(i%2)*118,y=25+Math.floor(i/2)*118;
      art+=rect(x,y,108,108,5,locker===key?"#dbeafe":"#f8fafc",locker===key?"#2563eb":"#94a3b8",locker===key?3:1)+txt(x+54,y+22,key,12,"#334155","middle",true)+txt(x+54,y+76,emoji,38,"#334155","middle")+rect(x+89,y+47,5,22,2,"#64748b");
    });
    art+=rect(54,272,18,9,2,"#475569")+rect(268,272,18,9,2,"#475569");
    set(card,"view",svg(285,"School locker with four labelled compartments; "+locker+" selected",art));
    set(card,"controls",grid(lockerData.map(([key])=>button(key,key,locker===key)).join("")));
    const current=lockerData.find(r=>r[0]===locker);
    set(card,"output",output('locker["'+locker+'"]',current[2]+" "+current[1],false,"Retrieved value"));
  },key=>{if(lockerData.some(r=>r[0]===key))locker=key;});
  // 02 — Smartphone properties (diagram).
  install("phone",card=>{
    let art=rect(14,13,111,252,18,"#1e293b")+rect(21,23,97,230,12,"#e0edff")+rect(48,28,43,10,5,"#1e293b")+'<circle cx="69" cy="104" r="29" fill="#bfdbfe"/>'+txt(69,112,"📱",27,"#334155","middle")+txt(69,155,"Smartphone",11,"#1e40af","middle",true)+rect(37,178,65,17,4,"#cbd5e1")+rect(37,178,51,17,4,"#16a34a")+txt(69,214,"78%",11,"#334155","middle");
    [["brand",'"Samsung"',"str","#2563eb"],["storage","128","int","#7c3aed"],["price","5999.99","float","#b45309"],["wifi","True","bool","#15803d"],["colour",'"Black"',"str","#2563eb"]].forEach(([k,v,t,c],i)=>{
      art+=path("M125 139 L140 139 L140 "+(34+i*51)+" L155 "+(34+i*51),"#94a3b8")+rect(155,11+i*51,178,44,6,"#f1f5f9","#cbd5e1")+txt(165,27+i*51,k,10,"#475569")+txt(165,44+i*51,v,13,"#17233b","start",true)+rect(276,22+i*51,49,20,5,c)+txt(300,36+i*51,t,11,"white","middle");
    });
    set(card,"view",svg(290,"Smartphone properties: brand string, storage integer, price float, wifi Boolean and colour string",art));
  });
  // 03 — Stationery shop. Preserve quantity input and selected radio during updates.
  const stockInitial={Pens:20,Books:15,Pencils:30}, stockIcons={Pens:"🖊️",Books:"📚",Pencils:"✏️",Rulers:"📏"};
  let stock={...stockInitial}, product="Pens", quantity="10", operation="# Select an operation";
  const stockValid=()=>quantity.trim()!==""&&Number.isSafeInteger(Number(quantity))&&Number(quantity)>=0;
  const stockCard=root.querySelector('[data-dn-sim="stock"]');
  if(stockCard){
    set(stockCard,"controls",'<div class="dn-caption">Product</div><div class="dn-radio" role="group" aria-label="Product">'+Object.keys(stockIcons).map(k=>'<label><input type="radio" name="dn-stock-product" value="'+k+'"'+(k===product?" checked":"")+">"+k+"</label>").join("")+'</div><label for="dn-stock-quantity" class="dn-caption">Quantity</label><input type="number" id="dn-stock-quantity" min="0" max="9007199254740991" step="1" value="10"><div data-stock-buttons></div>');
    const refreshButtons=()=>{
      const box=stockCard.querySelector("[data-stock-buttons]");
      const focused=document.activeElement?.dataset.dnAction;
      box.innerHTML=grid(button("save",product in stock?"Update stock":"Add product",null,"dn-primary",!stockValid())+button("remove","Remove product",null,"",!(product in stock)));
      if(focused)box.querySelector('[data-dn-action="'+focused+'"]:not(:disabled)')?.focus({preventScroll:true});
    };
    stockCard.addEventListener("change",e=>{
      if(e.target.name==="dn-stock-product" && e.target.value in stockIcons){product=e.target.value;refreshButtons();}
    });
    stockCard.addEventListener("input",e=>{if(e.target.id==="dn-stock-quantity"){quantity=e.target.value;refreshButtons();}});
    install("stock",card=>{
      let art=rect(7,8,326,164,7,"#c6a47e");
      const w=306/Math.max(3,Object.keys(stock).length);
      Object.entries(stock).forEach(([key,value],i)=>{
        const x=17+i*w,mid=x+(w-5)/2;
        art+=rect(x,18,w-5,144,4,"#fff7ed","#a9825b")+txt(mid,63,stockIcons[key],30,"#334155","middle")+txt(mid,95,key,12,"#713f12","middle",true)+txt(mid,129,value,String(value).length>5?12:24,"#1e293b","middle",true)+txt(mid,146,"in stock",10,"#64748b","middle");
      });
      set(card,"view",svg(180,"Stationery shelves: "+Object.entries(stock).map(([k,v])=>k+" "+v).join(", "),art));
      refreshButtons();
      set(card,"output",panel(caption("Executed Python instruction")+code(operation)+rule+caption("Current dictionary")+code("inventory = "+JSON.stringify(stock,null,4)),"dn-console"));
    },key=>{
      if(key==="save"&&stockValid()){stock[product]=Number(quantity);operation='inventory["'+product+'"] = '+Number(quantity);}
      if(key==="remove"&&product in stock){delete stock[product];operation='del inventory["'+product+'"]';}
      if(key==="reset"){stock={...stockInitial};operation="# Dictionary reset";}
    });
  }
  // 04 — Backpack, two nested containers.
  const bagData={pencil_case:{pen:"Blue pen",pencil:"HB pencil",eraser:"White eraser"},lunchbox:{food:"Sandwich",fruit:"Apple",drink:"Orange juice"}};
  const bagIcons={pen:"🖊️",pencil:"✏️",eraser:"🧽",food:"🥪",fruit:"🍎",drink:"🧃"};
  let bagPart="pencil_case",bagItem="pen";
  install("bag",card=>{
    let art=path("M147 34V23Q170 0 193 23V34","#64748b",8)+path("M101 47 Q62 57 65 116 L53 224","#64748b",13,{"stroke-linecap":"round"})+path("M239 47 Q278 57 275 116 L287 224","#64748b",13,{"stroke-linecap":"round"})+rect(75,28,190,218,45,"#1d4ed8","#1e3a8a",2)+'<path d="M94 90 Q170 25 246 90 L246 215 Q170 243 94 215Z" fill="#e2e8f0" stroke="#93c5fd" stroke-width="4"/>'+rect(111,65,81,106,4,"#b45309")+rect(120,68,69,100,3,"#fef3c7")+txt(154,90,"NOTEBOOK",10,"#92400e","middle")+path("M132 103H177M132 112H177M132 121H177","#c4a36c")+rect(117,144,105,76,13,bagPart==="lunchbox"?"#bbf7d0":"#86b9a1",bagPart==="lunchbox"?"#15803d":"#527c69",3)+txt(169,188,"Lunchbox",13,"#14532d","middle",true)+rect(119,100,119,40,19,bagPart==="pencil_case"?"#fde68a":"#f1c27d",bagPart==="pencil_case"?"#d97706":"#a16207",3)+path("M134 112H223","#92400e",2,{"stroke-dasharray":"3 2"})+txt(178,129,"Pencil case",11,"#713f12","middle",true);
    set(card,"view",svg(260,"Open backpack; "+bagPart.replace("_"," ")+" selected",art));
    set(card,"controls",segments(button("pencil_case","Pencil case",bagPart==="pencil_case")+button("lunchbox","Lunchbox",bagPart==="lunchbox"))+panel(caption("Contents of "+bagPart.replace("_"," "))+grid(Object.keys(bagData[bagPart]).map(k=>choice(k,bagIcons[k],k,bagItem===k)).join(""),3)));
    set(card,"output",caption("Path taken through the nested structure")+'<div class="dn-path"><span class="dn-blue">Backpack</span>›<span class="dn-amber">'+esc(bagPart.replace("_"," "))+'</span>›<span class="dn-green">'+esc(bagItem)+'</span></div>'+output('backpack["'+bagPart+'"]["'+bagItem+'"]',bagIcons[bagItem]+" "+bagData[bagPart][bagItem]));
  },key=>{if(key in bagData){bagPart=key;bagItem=Object.keys(bagData[key])[0];}else if(key in bagData[bagPart])bagItem=key;});
  // 05 — Nested access, three step navigator.
  let step=0;
  const stepCode=["backpack",'backpack["pencil_case"]','backpack["pencil_case"]["pen"]'];
  const stepText=["Start with the outer backpack dictionary. It contains two smaller dictionaries.","Use the pencil_case key to retrieve the dictionary containing the stationery.","Use the pen key inside the pencil case to retrieve the string Blue pen."];
  install("nested",card=>{
    const art=rect(17,8,306,254,15,"#dbeafe",step===0?"#1d4ed8":"#93c5fd",step===0?3:1)+txt(31,34,"🎒 backpack",14,"#1e40af","start",true)+rect(40,47,260,147,10,"#fef3c7",step===1?"#d97706":"#f0cc75",step===1?3:1)+txt(54,71,"pencil_case",13,"#92400e","start",true)+rect(57,84,226,42,6,step===2?"#bbf7d0":"#fffbeb",step===2?"#15803d":"#e2cf9d",step===2?3:1)+txt(69,110,"pen",14,"#17233b")+txt(271,110,"🖊️ Blue pen",13,"#166534","end",true)+txt(69,149,"pencil → HB pencil",13,"#475569")+txt(69,176,"eraser → White eraser",13,"#475569")+rect(40,207,260,39,6,"#ecfdf5","#86b9a1")+txt(54,232,"🥪 lunchbox",13,"#166534");
    set(card,"view",svg(270,stepText[step],art));
    set(card,"controls",'<div class="dn-row">'+caption("Step "+(step+1)+" of 3")+'<span class="dn-spacer"></span><div>'+button("previous","‹ Previous",null,"",step===0)+'</div><div>'+button("next","Next ›",null,"dn-primary",step===2)+'</div></div>');
    set(card,"output",panel(code(stepCode[step])+rule+esc(stepText[step])));
  },key=>{step=Math.max(0,Math.min(2,step+(key==="next"?1:key==="previous"?-1:0)));});
  // 06 — Refrigerator, dictionary keys and list indices.
  const fridge={fruits:["Apple","Banana","Orange"],drinks:["Milk","Water","Juice"],vegetables:["Carrot","Broccoli","Tomato"]};
  const fridgeEmoji={Apple:"🍎",Banana:"🍌",Orange:"🍊",Milk:"🥛",Water:"💧",Juice:"🧃",Carrot:"🥕",Broccoli:"🥦",Tomato:"🍅"};
  let shelf="fruits",fridgeIndex=0;
  install("fridge",card=>{
    let art=rect(49,7,242,300,16,"#94a3b8")+rect(60,18,220,277,10,"#f8fafc");
    Object.entries(fridge).forEach(([k,items],i)=>{
      art+=rect(69,26+i*88,202,78,5,shelf===k?"#dbeafe":"#e2e8f0",shelf===k?"#2563eb":"#cbd5e1",2)+txt(80,41+i*88,k,11,"#334155","start",true);
      items.forEach((v,j)=>{if(shelf===k&&fridgeIndex===j)art+=rect(80+j*63,46+i*88,54,48,7,"#bfdbfe","#2563eb");
        art+=txt(107+j*63,78+i*88,fridgeEmoji[v],29,"#334155","middle")+txt(107+j*63,98+i*88,"["+j+"]",10,"#475569","middle");});
    });
    art+=rect(63,307,23,8,2,"#64748b")+rect(254,307,23,8,2,"#64748b");
    set(card,"view",svg(320,"Refrigerator: "+shelf+" compartment, index "+fridgeIndex+" selected",art));
    set(card,"controls",caption("Select a compartment (dictionary key)")+segments(Object.keys(fridge).map(k=>button(k,k[0].toUpperCase()+k.slice(1),shelf===k)).join(""))+caption("Select an item (list index)")+grid(fridge[shelf].map((v,i)=>choice("index-"+i,fridgeEmoji[v],"["+i+"]",fridgeIndex===i,v)).join(""),3));
    set(card,"output",output('fridge["'+shelf+'"]['+fridgeIndex+']',fridge[shelf][fridgeIndex]));
  },key=>{if(key in fridge){shelf=key;fridgeIndex=0;}else if(/^index-[0-2]$/.test(key))fridgeIndex=Number(key.slice(-1));});
  // 07 — Shopping basket, list of dictionaries.
  const groceries=[{name:"Milk",price:24.99,quantity:2,emoji:"🥛"},{name:"Bread",price:18.5,quantity:1,emoji:"🍞"},{name:"Eggs",price:39.99,quantity:2,emoji:"🥚"}];
  let selectedProduct=0,selectedField="price";
  install("basket",card=>{
    let art=path("M102 65 Q170 -45 238 65","#64748b",10);
    groceries.forEach((item,i)=>{
      art+=rect(48+i*83,25+(i===1?-9:0),78,114,10,selectedProduct===i?"#dbeafe":"#f1f5f9",selectedProduct===i?"#2563eb":"#cbd5e1",selectedProduct===i?3:1)+txt(87+i*83,46,"["+i+"]",11,"#475569","middle")+txt(87+i*83,92,item.emoji,40,"#334155","middle")+txt(87+i*83,113,item.name,12,"#334155","middle");
    });
    art+='<path d="M26 124 L52 199 H288 L314 124Z" fill="#2563eb" stroke="#1e40af" stroke-width="2"/>';
    [66,100,134,168,202,236,270].forEach(x=>art+=path("M"+x+" 140 L"+x+" 186","#93c5fd",9,{"stroke-linecap":"round"}));
    art+=rect(20,119,300,16,7,"#1e40af");
    set(card,"view",svg(210,"Shopping basket with "+groceries[selectedProduct].name+" selected",art));
    set(card,"controls",grid(groceries.map((v,i)=>button("product-"+i,v.name,selectedProduct===i)).join(""),3)+'<div class="dn-field-card">'+caption("Dictionary at index "+selectedProduct)+["name","price","quantity"].map(k=>'<button class="dn-field" type="button" data-dn-action="'+k+'" aria-pressed="'+(selectedField===k)+'"><strong>'+k+'</strong><span>'+esc(groceries[selectedProduct][k])+"</span></button>").join("")+"</div>");
    set(card,"output",output('basket['+selectedProduct+']["'+selectedField+'"]',groceries[selectedProduct][selectedField],true,"Retrieved value"));
  },key=>{if(/^product-[0-2]$/.test(key))selectedProduct=Number(key.slice(-1));else if(["name","price","quantity"].includes(key))selectedField=key;});
  // 08 — Checkout; use cents for exact currency display.
  let processed=0;
  const cents=item=>Math.round(item.price*100)*item.quantity;
  const money=n=>(n/100).toFixed(2);
  install("checkout",card=>{
    const total=groceries.slice(0,processed).reduce((s,p)=>s+cents(p),0);
    set(card,"view",groceries.map((v,i)=>'<div class="dn-checkout-row '+(i<processed?"dn-done":"")+'"><span class="dn-emoji">'+v.emoji+'</span><div class="dn-spacer"><strong>'+v.name+"</strong>"+caption(v.quantity+" × R"+v.price.toFixed(2))+"</div>"+(i<processed?'<span class="dn-green-text">R'+money(cents(v))+' ✓</span>':caption("Unprocessed"))+"</div>").join(""));
    const last=groceries[processed-1];
    set(card,"output",rule+caption("Running total")+'<div class="dn-total">R'+money(total)+'</div><div class="dn-progress" role="progressbar" aria-label="Checkout progress" aria-valuemin="0" aria-valuemax="3" aria-valuenow="'+processed+'">'+svg(8,"Progress "+processed+" of 3",rect(0,0,340,8,4,"#e2e8f0")+rect(0,0,340*processed/3,8,4,"#16a34a"))+'</div>'+panel(code(processed===0?"total = 0":"product = basket["+(processed-1)+"]\n\nitem_total = "+last.price+" * "+last.quantity+"\n\ntotal = "+money(total)),"dn-console"));
    set(card,"controls",grid(button("reset","Reset")+button("next",processed===3?"Checkout complete ✓":"Process next product",null,"dn-primary",processed===3)));
  },key=>{if(key==="reset")processed=0;if(key==="next")processed=Math.min(3,processed+1);});
  // 09 — School hierarchy diagram and exact access path.
  install("school",card=>{
    let art=rect(100,5,140,52,8,"#dbeafe","#2563eb")+txt(170,27,"🏫",21,"#334155","middle")+txt(170,46,"School",12,"#1e40af","middle",true)+path("M170 57V73H84V88M170 73H256V88","#64748b",1.7);
    ["Grade 10","Grade 11"].forEach((grade,i)=>{art+=rect(15+i*172,88,138,50,7,"#ede9fe","#8b5cf6")+txt(84+i*172,108,"🚪",19,"#334155","middle")+txt(84+i*172,128,grade,12,"#5b21b6","middle",true);});
    art+=path("M84 138V155H43V173M84 155H126V173M256 138V155H214V173M256 155H297V173","#64748b",1.7);
    ["Ada","Lebo","Sam","Thabo"].forEach((name,i)=>{art+=rect(5+i*86,173,76,57,7,"#fef3c7","#d97706")+txt(43+i*86,195,"👤",20,"#334155","middle")+txt(43+i*86,218,name,12,"#92400e","middle",true);});
    [[85,90],[78,81],[92,88],[70,84]].forEach((marks,i)=>{const x=43+i*86;art+=path("M"+x+" 230 V251","#64748b")+rect(5+i*86,251,76,89,6,"#dcfce7","#16a34a")+txt(x,267,"Marks",10,"#166534","middle",true)+txt(x,287,"Maths",10,"#166534","middle")+txt(x,302,marks[0]+"%",13,"#14532d","middle",true)+txt(x,318,"Science",10,"#166534","middle")+txt(x,332,marks[1]+"%",13,"#14532d","middle",true);});
    set(card,"view",svg(360,"School hierarchy: grade 10 Ada and Lebo; grade 11 Sam and Thabo; each has maths and science marks",art));
  });
  const schoolPath=root.querySelector("[data-dn-school-path]");
  if(schoolPath){
    const nodes=[["🏫","School","school","Dictionary"],["🚪","Grade 10",'["grade_10"]',"List"],["👤","First learner","[0]","Dictionary"],["📋","Marks",'["marks"]',"Dictionary"],["📐","Mathematics mark",'["maths"]',"Integer"]];
    set(schoolPath,"view",nodes.map(([emoji,level,access,type],i)=>'<div class="dn-step-row '+(i===4?"dn-final":"")+'"><span class="dn-emoji">'+emoji+'</span><div><strong>'+esc(level)+"</strong>"+code(access)+"</div>"+caption(type)+"</div>"+(i<4?'<div class="dn-arrow" aria-hidden="true">↓</div>':"")).join("")+rule+'<div class="dn-row"><strong>Retrieved value</strong><span class="dn-spacer"></span><span class="dn-total">85</span></div>');
  }
})();