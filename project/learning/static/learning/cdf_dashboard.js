(() => {
"use strict";
const root=document.querySelector("[data-cdf-dashboard]");if(!root)return;
const rows=[["01","food",10],["01","tea",5],["02","food",20],["02","tea",30]],select=root.querySelector("[data-cdf-category]"),chart=root.querySelector("[data-cdf-chart]");
const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
function update(){
 const data=rows.filter(r=>select.value==="all"||r[1]===select.value),total=data.reduce((n,r)=>n+r[2],0),months=["01","02"],values=months.map(m=>data.filter(r=>r[0]===m).reduce((n,r)=>n+r[2],0));
 root.querySelector("[data-cdf-revenue]").textContent=String(total);root.querySelector("[data-cdf-count]").textContent=String(data.length);
 const table=node("table"),head=node("thead"),header=node("tr");for(const h of ["Month","Revenue (R)","Comparison (max R65)"]){const th=node("th",h);th.scope="col";header.append(th)}head.append(header);const body=node("tbody");
 months.forEach((m,i)=>{const row=node("tr"),cell=node("td"),p=node("progress");p.max=65;p.value=values[i];p.setAttribute("aria-label","Month "+m+": R"+values[i]);cell.append(p);row.append(node("td",m),node("td",String(values[i])),cell);body.append(row)});table.append(head,body);chart.replaceChildren(table);
}
select.addEventListener("change",update);update();
})();