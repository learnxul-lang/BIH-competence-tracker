"use strict";
// This worker lives inside a sandboxed, opaque-origin iframe. No app credentials.
const TS = "https://cdnjs.cloudflare.com/ajax/libs/typescript/5.9.3/typescript.min.js";
const YAML = "https://cdnjs.cloudflare.com/ajax/libs/js-yaml/4.1.1/js-yaml.min.js";
const emit = self.postMessage.bind(self);
function equal(a,b) {
  if (Object.is(a,b)) return true;
  if (!a || !b || typeof a !== "object" || typeof b !== "object" || Array.isArray(a)!==Array.isArray(b)) return false;
  const x=Object.keys(a).sort(), y=Object.keys(b).sort();
  return x.length===y.length && x.every((k,i)=>k===y[i] && equal(a[k],b[k]));
}
function network(code) {
  const g=JSON.parse(code);
  if(!Array.isArray(g.nodes)||!Array.isArray(g.links)||g.nodes.length>50||g.links.length>150||
     g.nodes.some(n=>typeof n!=="string"||n.length>40)||new Set(g.nodes).size!==g.nodes.length||
     !g.nodes.includes(g.from)||!g.nodes.includes(g.to)) throw Error("Use up to 50 unique nodes, 150 links, and valid from/to nodes.");
  const adjacency=new Map(g.nodes.map(n=>[n,[]]));
  for(const e of g.links){if(!Array.isArray(e)||e.length!==2||!adjacency.has(e[0])||!adjacency.has(e[1]))throw Error("Invalid link.");adjacency.get(e[0]).push(e[1]);adjacency.get(e[1]).push(e[0]);}
  const seen=new Set([g.from]), queue=[[g.from]];
  while(queue.length){const path=queue.shift(), n=path.at(-1);if(n===g.to)return "Reachable: "+path.join(" → ")+"\nHops: "+(path.length-1);
    for(const next of adjacency.get(n))if(!seen.has(next)){seen.add(next);queue.push([...path,next]);}}
  return "Unreachable";
}
self.onmessage=async ({data})=>{
  const {id,language,source,cases,mode}=data;
  let output="", rows=[];
  const append=(...args)=>{for(const x of args){let v;try{v=typeof x==="string"?x:JSON.stringify(x);}catch(_){v="[unprintable]";}output+=(String(v).slice(0,2000)+" ");output=output.slice(0,12000);}output=(output.trimEnd()+"\n").slice(0,12000);};
  try {
    if(language==="json"){append("Valid JSON",JSON.parse(source));}
    else if(language==="yaml"){importScripts(YAML); const result=self.jsyaml.load(source,{schema:self.jsyaml.JSON_SCHEMA});append("Valid YAML",result);}
    else if(language==="network"){append(network(source));}
    else if(language==="javascript"||language==="typescript"){
      let code=source;
      if(language==="typescript"){
        importScripts(TS);
        const result=self.ts.transpileModule(source,{compilerOptions:{target:self.ts.ScriptTarget.ES2022,module:self.ts.ModuleKind.None},reportDiagnostics:true});
        const errors=(result.diagnostics||[]).filter(d=>d.category===self.ts.DiagnosticCategory.Error);
        if(errors.length)throw Error(errors.map(d=>self.ts.flattenDiagnosticMessageText(d.messageText,"\n")).join("\n"));
        code=result.outputText;
      }
      const console={log:append,info:append,warn:append,error:append};
      if(mode==="test"){
        for(const c of cases){
          let passed=false,detail="Result did not match";
          try{
            if(!/^[A-Za-z][A-Za-z0-9_]{0,79}$/.test(c.function))throw Error("Invalid function name");
            const fn=new Function("console","args",code+"\nreturn "+c.function+"(...args);");
            passed=equal(await fn(console,c.args),c.expected);
            if(passed)detail="Matched expected result";
          }catch(e){detail=String(e).slice(0,160);}
          rows.push({name:c.name,passed,detail});
        }
      }else{
        await new Function("console","return (async()=>{\n"+code+"\n})();")(console);
        if(!output)append("Completed");
      }
    }else throw Error("Unsupported tool");
    emit({id,output,rows,ok:true});
  }catch(e){emit({id,output:(output+"\n"+String(e)).slice(0,12000),rows:[],ok:false});}
};
