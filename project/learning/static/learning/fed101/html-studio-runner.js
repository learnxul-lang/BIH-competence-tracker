/* Trusted HTML-only browser renderer. Learner scripts and external resources never run. */
(() => {
    "use strict";
    if (window.parent === window) {
        document.body.textContent = "Open an HTML lesson to use the Studio.";
        return;
    }
    const send = (type, data = {}) => window.parent.postMessage({type, ...data}, window.location.origin);
    const allowed = new Set("a abbr address article aside b bdi bdo blockquote br button caption cite code col colgroup data datalist dd del details dfn dialog div dl dt em fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr i img input ins kbd label legend li main mark meter nav ol optgroup option output p pre progress q rp rt ruby s samp section select small span strong sub summary sup table tbody td textarea tfoot th thead time tr u ul var wbr".split(" "));
    const globalAttrs = new Set("id class title lang dir hidden tabindex role style".split(" "));
    const attrs = new Set("alt width height loading src href for name type value placeholder required min max step minlength maxlength pattern multiple checked selected disabled readonly autocomplete size rows cols wrap accept scope colspan rowspan headers open start reversed datetime label list form method action novalidate formnovalidate".split(" "));
    const inputTypes = new Set("text email password url tel search number range date time month week datetime-local color checkbox radio button submit reset hidden".split(" "));
    const noCarry = new Set(["script","iframe","frame","frameset","object","embed","base","link","meta","style","noscript","template","svg","math","audio","video","source"]);
    const fixture = "data:image/svg+xml," + encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 240"><rect width="480" height="240" rx="14" fill="#e2f2f4"/><rect x="72" y="29" width="336" height="156" rx="13" fill="#193449"/><rect x="85" y="42" width="310" height="130" rx="5" fill="#f4fbfc"/><path d="M171 76 L139 106 L171 136 M309 76 L341 106 L309 136 M253 72 L222 141" fill="none" stroke="#096d79" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/><path d="M38 198 H442 L407 221 H73 Z" fill="#80aeb5"/></svg>'
    );
    const styleNode = document.createElement("style");
    document.head.append(styleNode);
    let sequence = -1, nodes = [], highlighted = null, blocked = 0, visited = 0;
    let latestFormState = "";
    const clip = (value, n = 160) => String(value || "").trim().slice(0, n);
    const normalized = value => String(value || "").replace(/\s+/g," ").trim();
    const hasText = value => normalized(value).length > 0;
    const safeImage = value => value === "demo-image" ? fixture :
        /^data:image\/(?:png|jpeg|gif|webp);base64,[a-z\d+/=]+$/i.test(value) && value.length <= 12000 ? value : "";
    // DOMParser operates in this opaque, network-denied frame; only an explicitly
    // allowed reconstruction is placed in the live document. No node or attribute
    // from learner source is adopted wholesale.
    function copyAttributes(from, to, tag) {
        for (const attr of from.attributes) {
            const key = attr.name.toLowerCase(), value = attr.value;
            if (key.startsWith("on") || key === "srcdoc" || key === "action" || key === "formaction" || key === "method" ||
                key === "target" || key === "ping" || key === "srcset" || key === "autofocus" || key === "accesskey") {
                blocked++;
                continue;
            }
            if (key === "src") {
                const image = tag === "img" ? safeImage(value) : "";
                if (image) to.setAttribute("src", image);
                else blocked++;
                continue;
            }
            if (key === "href") {
                if (tag === "a" && value.startsWith("#")) to.setAttribute("href", value);
                else blocked++;
                continue;
            }
            if (key === "type" && tag === "input" && !inputTypes.has(value.toLowerCase())) {
                blocked++;
                continue;
            }
            if (!globalAttrs.has(key) && !attrs.has(key) && !/^aria-[a-z-]+$/.test(key)) continue;
            // Preserve safe semantic and inline presentation attributes.
            // Ignore form submission bypass attributes and never copy arbitrary URLs.
            if (key === "formnovalidate" || key === "novalidate") {
                blocked++;
                continue;
            }
            to.setAttribute(key, value);
        }
        if (tag === "form") to.setAttribute("autocomplete","off");
        if (tag === "input" || tag === "textarea") to.setAttribute("autocomplete","off");
    }
    function reconstruct(node, depth = 0) {
        if (++visited > 600 || depth > 45) { blocked++; return null; }
        if (node.nodeType === Node.TEXT_NODE) return document.createTextNode(node.textContent);
        if (node.nodeType !== Node.ELEMENT_NODE) return null;
        const tag = node.localName.toLowerCase();
        if (node.namespaceURI !== "http://www.w3.org/1999/xhtml" || noCarry.has(tag)) {
            blocked++;
            return null;
        }
        if (!allowed.has(tag)) {
            blocked++;
            const fragment = document.createDocumentFragment();
            for (const child of node.childNodes) {
                const output = reconstruct(child, depth + 1);
                if (output) fragment.append(output);
            }
            return fragment;
        }
        const result = document.createElement(tag);
        copyAttributes(node,result,tag);
        for (const child of node.childNodes) {
            const output = reconstruct(child,depth + 1);
            if (output) result.append(output);
        }
        return result;
    }
    function clearHighlight() {
        if (!highlighted) return;
        const {node, old, priority, offset, offsetPriority} = highlighted;
        if (old) node.style.setProperty("outline",old,priority); else node.style.removeProperty("outline");
        if (offset) node.style.setProperty("outline-offset",offset,offsetPriority); else node.style.removeProperty("outline-offset");
        highlighted = null;
    }
    function highlight(index) {
        clearHighlight();
        const node = nodes[index];
        if (!node) return;
        highlighted = {node,old:node.style.getPropertyValue("outline"),priority:node.style.getPropertyPriority("outline"),
            offset:node.style.getPropertyValue("outline-offset"),offsetPriority:node.style.getPropertyPriority("outline-offset")};
        node.style.setProperty("outline","3px solid #d97706","important");
        node.style.setProperty("outline-offset","2px","important");
        node.scrollIntoView({block:"nearest",inline:"nearest"});
    }
    function tree(node, depth = 0) {
        if (nodes.length >= 220 || depth > 16) return null;
        const id = nodes.length;
        nodes.push(node);
        const tag = node.localName, ident = clip(node.getAttribute("id"),50), cls = clip(node.getAttribute("class"),70);
        const label = "<" + tag + (ident ? ' id="' + ident + '"' : "") + (cls ? ' class="' + cls + '"' : "") + ">";
        const text = clip(normalized(Array.from(node.childNodes).filter(n=>n.nodeType===Node.TEXT_NODE).map(n=>n.textContent).join(" ")),85);
        const children = [];
        for (const child of node.children) { const item = tree(child,depth+1); if (item) children.push(item); }
        return {id,label,text,children};
    }
    function accessibleName(el) {
        const aria = el.getAttribute("aria-label");
        if (hasText(aria)) return clip(aria);
        const labelled = (el.getAttribute("aria-labelledby") || "").split(/\s+/).map(id => id && document.getElementById(id)?.textContent).filter(Boolean).join(" ");
        if (hasText(labelled)) return clip(labelled);
        if (el.labels) {
            const names = Array.from(el.labels).map(label => label.textContent).join(" ");
            if (hasText(names)) return clip(names);
        }
        if (el.localName === "button" || el.localName === "a") return clip(el.textContent);
        if (el.localName === "input" && ["submit","button","reset"].includes(el.type)) return clip(el.value || el.type);
        if (hasText(el.getAttribute("title"))) return clip(el.getAttribute("title"));
        return "";
    }
    const controlNodes = () => Array.from(document.body.querySelectorAll("input:not([type=hidden]),select,textarea,button"));
    function formControls() {
        return controlNodes().slice(0,80).map(el => ({
            kind:el.localName==="input" ? "input: "+el.type : el.localName,
            label:accessibleName(el) || "(no accessible label found)",
            name:clip(el.getAttribute("name")),
            constraints:["required","min","max","step","minlength","maxlength","pattern"].filter(key=>el.hasAttribute(key)).map(key=>key+(key==="required"?"":"="+clip(el.getAttribute(key),55))).join(" · ") || "No listed constraint",
            validity: el.willValidate ? (el.validity.valid ? "Browser constraints satisfied" : "Needs valid input") : "Not a validating control"
        }));
    }
    function reportForms() {
        const controls = formControls(), serialized = JSON.stringify(controls);
        if (serialized === latestFormState) return;
        latestFormState = serialized;
        send("html-studio-form-state",{sequence,controls});
    }
    function validate(form) {
        const okay = HTMLFormElement.prototype.reportValidity.call(form);
        send("html-studio-feedback",{sequence,message:okay ? "Browser constraints satisfied — nothing submitted." : "Browser validation blocked the form. Correct the highlighted field."});
        reportForms();
    }
    document.addEventListener("click",event=>{
        const link = event.target.closest?.("a");
        if (link) {
            event.preventDefault();
            const href=link.getAttribute("href");
            if (href?.startsWith("#")) {
                let id=href.slice(1);
                try { id=decodeURIComponent(id); } catch (_) {}
                if (id) document.getElementById(id)?.scrollIntoView({block:"start"});
            }
            return;
        }
        const button = event.target.closest?.("button,input");
        if (button?.form && ["submit","image"].includes(button.type)) {
            event.preventDefault();
            validate(button.form);
        }
    },true);
    document.addEventListener("submit",event=>{event.preventDefault();validate(event.target);},true);
    document.addEventListener("keydown",event=>{
        if (event.key==="Enter" && event.target.localName==="input" &&
            event.target.form && !["button","submit","reset","checkbox","radio"].includes(event.target.type)) {
            event.preventDefault();
            validate(event.target.form);
        }
    });
    document.addEventListener("input",reportForms);
    document.addEventListener("change",reportForms);
    function render(code, seq, suppliedCss = null) {
        clearHighlight();
        sequence = seq; blocked = 0; visited = 0; nodes = []; latestFormState="";
        const parsed = new DOMParser().parseFromString(code,"text/html");
        const meta = key => clip(parsed.querySelector('meta[name="'+key+'" i]')?.getAttribute("content"),350);
        const metadata = {title:clip(parsed.title,200), description:meta("description"),
            canonical:clip(parsed.querySelector('link[rel~="canonical" i]')?.getAttribute("href"),350),
            robots:meta("robots"),viewport:meta("viewport"),
            lang:clip(parsed.documentElement.getAttribute("lang"),60),
            charset:clip(parsed.querySelector("meta[charset]")?.getAttribute("charset"),60),
            doctype:parsed.doctype?.name.toLowerCase()==="html"};
        const resources = Array.from(parsed.querySelectorAll("link[href],script[src],img[src],iframe[src],source[src],video[src],audio[src],object[data]")).slice(0,40).map(el=>({
            tag:el.localName, value:clip(el.getAttribute("src") || el.getAttribute("href") || el.getAttribute("data"),140),
            note:el.localName==="img" && safeImage(el.getAttribute("src") || "") ? "Local image fixture/data" :
                el.localName==="link" && el.rel.toLowerCase().split(/\s+/).includes("canonical") ? "Metadata only" : "Reference only; not loaded",
            defer:el.localName==="script" && el.hasAttribute("defer")
        }));
        const fragment=document.createDocumentFragment();
        for (const node of parsed.body.childNodes) { const output=reconstruct(node); if (output) fragment.append(output); }
        for (const el of [document.documentElement,document.body])
            for (const attr of Array.from(el.attributes)) el.removeAttribute(attr.name);
        copyAttributes(parsed.documentElement,document.documentElement,"html");
        copyAttributes(parsed.body,document.body,"body");
        document.documentElement.lang=metadata.lang || "en";
        document.title=metadata.title || "Untitled HTML document";
        styleNode.textContent = suppliedCss === null ? Array.from(parsed.querySelectorAll("style")).map(el=>el.textContent).join("\n").slice(0,12000) : suppliedCss;
        document.body.replaceChildren(fragment);
        const model=tree(document.body);
        const headings=Array.from(document.body.querySelectorAll("h1,h2,h3,h4,h5,h6")).map(e=>({tag:e.localName,text:clip(e.textContent,120)}));
        const landmarks=Array.from(document.body.querySelectorAll("header,nav,main,article,section,aside,footer")).slice(0,80).map(el=>({tag:el.localName,name:clip(el.getAttribute("aria-label") || el.querySelector("h1,h2,h3,h4,h5,h6")?.textContent || el.textContent,90)}));
        const images=Array.from(document.body.querySelectorAll("img"));
        const missingAlt=images.filter(el=>!el.hasAttribute("alt")).length;
        const altEmpty=images.filter(el=>el.hasAttribute("alt") && el.getAttribute("alt")==="").length;
        const missingDimensions=images.filter(el=>!el.hasAttribute("width") || !el.hasAttribute("height")).length;
        const controls=formControls();
        const unlabeled=controls.filter(c=>c.label==="(no accessible label found)").length;
        const ids=Array.from(document.body.querySelectorAll("[id]")).map(el=>el.id);
        const duplicates=Array.from(new Set(ids.filter((id,i)=>ids.indexOf(id)!==i))).slice(0,20);
        const headingGaps=headings.filter((h,i)=>i>0 && Number(h.tag[1])>Number(headings[i-1].tag[1])+1).length;
        const mainCount=document.body.querySelectorAll("main").length;
        const links=document.body.querySelectorAll("a[href]").length;
        const readiness=[
            ["HTML doctype",metadata.doctype,"Use <!DOCTYPE html> in standalone documents."],
            ["Document language",!!metadata.lang,"Set lang on the html element."],
            ["Title",!!metadata.title,"Identify the document in its head."],
            ["Viewport metadata",!!metadata.viewport,"Support responsive layouts."],
            ["Unique IDs",!duplicates.length,duplicates.length ? "Repeated IDs: "+duplicates.join(", ") : "No repeated IDs found."],
            ["Image dimensions",!missingDimensions,missingDimensions ? missingDimensions+" image(s) lack width or height." : "No missing dimensions observed."],
            ["Main landmark",mainCount===1,"Found "+mainCount+" main element(s); typically use one visible main."],
        ].map(([label,okay,detail])=>({label,okay,detail}));
        const accessibility=[
            {label:"Controls without a basic name",count:unlabeled,detail:"Check visible labels, native text and accessible names."},
            {label:"Images missing alt",count:missingAlt,detail:altEmpty+" image(s) use empty alt; confirm they are decorative."},
            {label:"Heading level jumps",count:headingGaps,detail:"Use a meaningful heading hierarchy."},
            {label:"Duplicate IDs",count:duplicates.length,detail:duplicates.length ? duplicates.join(", ") : "No repeated IDs found."}
        ];
        latestFormState=JSON.stringify(controls);
        send("html-studio-rendered",{sequence,metadata,tree:model,headings,landmarks,controls,accessibility,readiness,resources,
            metrics:{elements:document.body.querySelectorAll("*").length,headings:headings.length,links,forms:document.body.querySelectorAll("form").length},
            blocked,treeLimited:nodes.length>=220 || visited>600});
        if (suppliedCss !== null) reportMeasurement();
    }
    const cssMode = new URLSearchParams(location.search).get("mode") === "css-studio";
    function reportMeasurement() {
        const el = document.getElementById("demo-target") || document.body.firstElementChild;
        if (!el) { send("css-studio-measurement", {sequence, measurement: null}); return; }
        const styles = getComputedStyle(el), rect = el.getBoundingClientRect();
        send("css-studio-measurement", {sequence, measurement: {
          element: el.localName + (el.id ? "#" + clip(el.id, 60) : ""),
          width: styles.width, borderBox: Math.round(rect.width * 10) / 10 + "px",
          padding: styles.paddingLeft + " / " + styles.paddingRight,
          border: styles.borderLeftWidth + " / " + styles.borderRightWidth,
          sizing: styles.boxSizing
        }});
    }
    if (cssMode) window.addEventListener("resize", reportMeasurement);
    window.addEventListener("message",event=>{
        if (event.source!==window.parent || event.origin!==window.location.origin || !event.data) return;
        const d=event.data;
        if (d.type==="html-studio-render" && Number.isSafeInteger(d.sequence) && d.sequence>sequence && typeof d.source==="string" && d.source.length<=12000) {
            try {
                if (cssMode && (typeof d.css !== "string" || d.css.length > 4000)) return;
                render(d.source,d.sequence,cssMode ? d.css : null);
            }
            catch (_) {send("html-studio-error",{sequence:d.sequence,message:"Preview could not render this source. Simplify the HTML or reset the example."});}
        } else if (d.type==="html-studio-highlight" && d.sequence===sequence && Number.isInteger(d.index)) highlight(d.index);
    });
    send("html-studio-ready");
})();
