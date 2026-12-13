import fs from "node:fs/promises";
import {performance} from "node:perf_hooks";
const binary=await fs.readFile(new URL("./target/wasm32-unknown-unknown/release/dermascan_graph_kernel.wasm",import.meta.url));
const wasm=(await WebAssembly.instantiate(binary)).instance.exports;
function js(n,edges){
  const parent=new Uint32Array(n);
  for(let i=0;i<n;i++)parent[i]=i;
  const find=a=>{while(parent[a]!==a){parent[a]=parent[parent[a]];a=parent[a];}return a;};
  let count=n;
  for(let i=0;i<edges.length;i+=2){
    const a=edges[i],b=edges[i+1];if(a>=n||b>=n)return 0xffffffff;
    const x=find(a),y=find(b);if(x!==y){parent[x]=y;count--;}
  }return count;
}
const results=[];
for(const n of [1000,5000,10000,25000,50000]){
  const rows=[];
  for(let i=1;i<n;i++)if(i%200)rows.push(i-1,i);
  const edges=Uint32Array.from(rows),expected=js(n,edges);
  const methods={
    javascript:()=>js(n,edges),
    wasm_per_edge:()=>{wasm.graph_init(n);for(let i=0;i<edges.length;i+=2)if(!wasm.graph_link(edges[i],edges[i+1]))throw Error("Invalid edge");return wasm.graph_count();},
    wasm_bulk:()=>{const pointer=wasm.graph_buffer(edges.length);new Uint32Array(wasm.memory.buffer,pointer,edges.length).set(edges);return wasm.graph_components_bulk(n,edges.length/2);},
  };
  for(const [method,run] of Object.entries(methods)){
    for(let i=0;i<5;i++)if(run()!==expected)throw Error("Differential failure");
    const samples=[];
    for(let i=0;i<31;i++){const start=performance.now();const result=run();samples.push(performance.now()-start);if(result!==expected)throw Error("Differential failure");}
    samples.sort((a,b)=>a-b);
    results.push({nodes:n,edges:edges.length/2,method,components:expected,median_ms:samples[15],p95_ms:samples[29],input_bytes:edges.byteLength,wasm_memory_bytes:wasm.memory.buffer.byteLength});
  }
}
const result={scope:"Synthetic connectivity experiment in Node, allocation and bulk transfer included; no browser Worker startup or GPU measured",active_in_production:false,wasm_bytes:binary.byteLength,results};
await fs.writeFile(new URL("../../reports/verification/advanced-wasm-bulk.json",import.meta.url),JSON.stringify(result,null,2));
console.log(JSON.stringify(result,null,2));
