/* Local live HTML Studio. No learner code is sent to Django or stored. */
(() => {
    "use strict";
    const root = document.querySelector("[data-html-studio]");
    if (!root) return;
    const data = JSON.parse(document.getElementById("fed-html-studio-data").textContent);
    const q = selector => root.querySelector(selector);
    const source = q("#fed-studio-source"), experiments = q("#fed-studio-experiment");
    const frame = q("[data-studio-frame]"), status = q("[data-studio-status]");
    const feedback = q("[data-studio-feedback]"), metrics = q("[data-studio-metrics]");
    const inspector = q("[data-studio-inspector]"), notice = q("[data-studio-notice]");
    const auto = q("[data-studio-auto]");
    const panels = Array.from(root.querySelectorAll("[data-studio-panel]"));
    const possible = new Set(panels.map(b=>b.dataset.studioPanel));
    let ready=false, sequence=0, requested=0, rendered=null, pendingTimer=null, selected=null;
    let panel = possible.has(data.focus) ? data.focus : "tree", experiment = 0;
    const drafts = data.experiments.map(item=>item.source);
    const blank='<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>My webpage</title>\n</head>\n<body>\n  \n</body>\n</html>';
    function text(tag,value,className="") {
        const el=document.createElement(tag);
        if(className)el.className=className;
        el.textContent=String(value ?? "");
        return el;
    }
    function contentCard(label,detail,extra="") {
        const div=document.createElement("div");
        div.append(text("strong",label),text("p",detail));
        if(extra)div.append(text("p",extra,"fed-small"));
        return div;
    }
    function cards(items) {
        const div=document.createElement("div");div.className="fed-studio-inspector-cards";
        div.append(...items);return div;
    }
    function send() {
        clearTimeout(pendingTimer);
        if(!ready) {status.textContent="Starting local preview…";return;}
        if(source.value.length>12000){status.textContent="Use no more than 12,000 characters.";return;}
        requested=++sequence;
        feedback.hidden=true;
        selected=null;
        frame.contentWindow.postMessage({type:"html-studio-render",sequence:requested,source:source.value},"*");
        status.textContent="Updating preview…";
    }
    function schedule() {
        clearTimeout(pendingTimer);
        if(auto.checked){status.textContent="Updating as you type…";pendingTimer=setTimeout(send,150);}
        else{status.textContent="Code changed. Select Run HTML to update the preview.";}
    }
    function positionCaret() {
        const position=source.value.lastIndexOf("</body>");
        const cursor=position>=0 ? position : source.value.length;
        source.setSelectionRange(cursor,cursor);
    }
    function loadExperiment(index) {
        drafts[experiment]=source.value;
        experiment=index;
        const e=data.experiments[index];
        source.value=drafts[index];
        q("[data-studio-goal]").textContent=e.goal;
        q("[data-studio-task]").textContent=e.task;
        q("[data-studio-expected]").textContent=e.expected;
        positionCaret();send();
    }
    function appendTree(parent,node) {
        const li=document.createElement("li"), button=text("button",node.label,"fed-studio-node");
        button.type="button";
        button.dataset.studioNode=String(node.id);
        button.setAttribute("aria-pressed",String(node.id===selected));
        button.addEventListener("click",()=>{
            if(!rendered || rendered.sequence!==requested)return;
            selected=node.id;
            for(const btn of inspector.querySelectorAll("[data-studio-node]")) btn.setAttribute("aria-pressed",String(Number(btn.dataset.studioNode)===selected));
            frame.contentWindow.postMessage({type:"html-studio-highlight",sequence:rendered.sequence,index:node.id},"*");
        });
        li.append(button);
        if(node.text)li.append(text("span"," "+node.text,"fed-studio-tree-text"));
        if(node.children?.length){
            const ul=document.createElement("ul");
            for(const child of node.children)appendTree(ul,child);
            li.append(ul);
        }
        parent.append(li);
    }
    function renderMetrics() {
        const counts=rendered.metrics;
        metrics.replaceChildren(...[["Elements",counts.elements],["Headings",counts.headings],["Local links",counts.links],["Forms",counts.forms]].map(([name,count])=>{
            const div=document.createElement("div");
            div.append(text("strong",count),text("span",name));return div;
        }));
    }
    function renderInspector() {
        for(const button of panels)button.setAttribute("aria-pressed",String(button.dataset.studioPanel===panel));
        if(!rendered)return;
        inspector.replaceChildren();
        if(panel==="tree"){
            const shell=cards([contentCard("<html"+(rendered.metadata.lang?' lang="'+rendered.metadata.lang+'"':"")+">","Document root"),
                contentCard("<head>",rendered.metadata.title || "Untitled","Head metadata is available in the Metadata / SEO panel.")]);
            const ul=document.createElement("ul");ul.className="fed-studio-tree";
            if(rendered.tree)appendTree(ul,rendered.tree);
            inspector.append(shell,text("p","Body tree — choose an element to highlight its rendered box."),ul);
        }else if(panel==="structure"){
            inspector.append(text("h4","Semantic regions"));
            inspector.append(rendered.landmarks.length?cards(rendered.landmarks.map(x=>contentCard("<"+x.tag+">",x.name || "(no text)"))):text("p","No supported semantic regions yet. Try main, article, nav or header."));
            inspector.append(text("h4","Heading outline"));
            inspector.append(rendered.headings.length?cards(rendered.headings.map(x=>contentCard(x.tag.toUpperCase(),x.text || "(empty heading)"))):text("p","No headings found. Insert an h1."));
        }else if(panel==="forms"){
            inspector.append(text("p","Enter fictional values in the rendered form to see native constraint observations. Form data is not transmitted."));
            inspector.append(rendered.controls.length?cards(rendered.controls.map(x=>contentCard(x.kind,x.label+(x.name?" · name="+x.name:""),x.constraints+" · "+x.validity))):text("p","No visible form controls yet. Insert an input or button."));
        }else if(panel==="accessibility"){
            inspector.append(text("p","Basic markup observations only. Test keyboard access, zoom, contrast and assistive technology separately."));
            inspector.append(cards(rendered.accessibility.map(x=>contentCard(x.label+": "+x.count,x.detail))));
        }else if(panel==="metadata"){
            const m=rendered.metadata, snippet=document.createElement("div");snippet.className="fed-studio-snippet-preview";
            snippet.append(text("small",m.canonical||"example.test › lesson"),text("strong",m.title||"Untitled document"),text("p",m.description||"No meta description supplied."));
            inspector.append(text("h4","Illustrative search snippet"),snippet,text("p","Search engines may choose different snippets. This is not an indexing or ranking prediction."));
            inspector.append(cards([contentCard("Title",m.title||"Missing"),contentCard("Description",m.description||"Missing"),
                contentCard("Canonical URL",m.canonical||"Not declared"),contentCard("Robots",m.robots||"Not declared","Robots metadata is not access control."),
                contentCard("Language",m.lang||"Missing"),contentCard("Viewport",m.viewport||"Missing"),contentCard("Encoding",m.charset||"Not declared")]));
        }else if(panel==="readiness"){
            inspector.append(text("p","Live document observations, not a production certification."));
            inspector.append(cards(rendered.readiness.map(x=>contentCard(x.label,x.okay?"Observed / no issue found":"Review needed",x.detail))));
            inspector.append(text("h4","Declared resources"));
            inspector.append(rendered.resources.length?cards(rendered.resources.map(x=>contentCard("<"+x.tag+">"+(x.defer?" · defer":""),x.value,x.note))):text("p","No listed resource references."));
        }
    }
    window.addEventListener("message",event=>{
        if(event.source!==frame.contentWindow||event.origin!=="null"||!event.data)return;
        const message=event.data;
        if(message.type==="html-studio-ready"){
            ready=true;send();
        }else if(message.type==="html-studio-rendered"&&message.sequence===requested){
            rendered=message;
            q("[data-studio-tab-title]").textContent=message.metadata.title||"Untitled document";
            status.textContent="Preview updated locally.";
            selected=null;renderMetrics();renderInspector();
            notice.hidden=!message.blocked&&!message.treeLimited;
            notice.textContent=(message.blocked?message.blocked+" unsupported or restricted markup item(s) were omitted or neutralized. Learner scripts and external resources are not executed here. ":"")+(message.treeLimited?"Large document: tree display is limited.":"");
        }else if(message.type==="html-studio-error"&&message.sequence===requested){
            status.textContent=message.message;
        }else if(message.type==="html-studio-feedback"&&message.sequence===requested){
            feedback.hidden=false;feedback.textContent=message.message;
        }else if(message.type==="html-studio-form-state"&&rendered&&message.sequence===rendered.sequence&&message.sequence===requested){
            rendered.controls=message.controls;
            if(panel==="forms")renderInspector();
        }
    });
    // Set the exact iframe URL after registering the opaque-origin message listener.
    frame.src=root.dataset.studioRunner;
    source.addEventListener("input",()=>{drafts[experiment]=source.value;schedule();});
    experiments.addEventListener("change",()=>loadExperiment(Number(experiments.value)));
    auto.addEventListener("change",()=>{if(auto.checked)send();else{clearTimeout(pendingTimer);status.textContent="Live update paused. Run HTML updates the preview."; }});
    q("[data-studio-run]").addEventListener("click",send);
    q("[data-studio-reset]").addEventListener("click",()=>{source.value=data.experiments[experiment].source;drafts[experiment]=source.value;positionCaret();send();});
    q("[data-studio-blank]").addEventListener("click",()=>{source.value=blank;drafts[experiment]=source.value;positionCaret();send();});
    for(const btn of root.querySelectorAll("[data-studio-insert]"))btn.addEventListener("click",()=>{
        const code=data.snippets[Number(btn.dataset.studioInsert)].code, start=source.selectionStart, end=source.selectionEnd;
        if(source.value.length-(end-start)+code.length+2>12000){status.textContent="Code exceeds the 12,000-character limit.";return;}
        source.setRangeText("\n"+code+"\n",start,end,"end");source.focus();
        drafts[experiment]=source.value;schedule();
    });
    for(const btn of root.querySelectorAll("[data-studio-width]"))btn.addEventListener("click",()=>{
        q("[data-studio-viewport]").dataset.width=btn.dataset.studioWidth;
        for(const other of root.querySelectorAll("[data-studio-width]"))other.setAttribute("aria-pressed",String(other===btn));
    });
    for(const btn of panels)btn.addEventListener("click",()=>{panel=btn.dataset.studioPanel;renderInspector();});
    positionCaret();renderInspector();
})();
