"use strict";
// Two prepared cases: no arbitrary code is executed by this teaching widget.
(() => {
  document.querySelectorAll("[data-mastery-demo]").forEach(root=>{
    const tabs=root.querySelector("[data-mastery-tabs]");
    const buttons=[...root.querySelectorAll("[data-mastery-case]")];
    const cases=[...root.querySelectorAll("[data-mastery-example]")];
    if(!tabs||buttons.length!==cases.length||!cases.length)return;
    function show(index){
      if(!Number.isInteger(index)||index<0||index>=cases.length)return;
      cases.forEach((item,i)=>{item.hidden=i!==index;if(i!==index)item.querySelectorAll("details").forEach(d=>{d.open=false;});});
      buttons.forEach((button,i)=>button.setAttribute("aria-pressed",String(i===index)));
    }
    buttons.forEach((button,i)=>button.addEventListener("click",()=>show(i)));
    tabs.hidden=false;show(0);
  });
})();
