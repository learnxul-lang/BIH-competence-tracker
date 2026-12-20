"use strict";
(() => {
  const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
  for(const root of document.querySelectorAll("[data-ds101-sql]")){
    const data=JSON.parse(document.getElementById(root.dataset.ds101Sql).textContent);
    const label=el("label","Query scenario "),select=el("select"),code=el("pre"),output=el("div"),note=el("p");
    note.setAttribute("role","status");output.className="ds101-visual";
    data.choices.forEach((item,i)=>{const option=el("option",item.label);option.value=i;select.append(option);});
    label.append(select);root.append(label,code,output,note);
    const draw=()=>{
      const d=data.choices[Number(select.value)],table=el("table"),head=el("thead"),body=el("tbody"),tr=el("tr");
      code.textContent=d.sql+";";d.columns.forEach(c=>{const h=el("th",c);h.scope="col";tr.append(h);});head.append(tr);
      for(const row of d.rows){const r=el("tr");row.forEach(v=>r.append(el("td",v===null?"NULL":v)));body.append(r);}
      table.append(head,body);output.replaceChildren(table);note.textContent=d.rows.length+" result rows · "+d.explanation;
    };
    select.addEventListener("change",draw);draw();
  }
})();
