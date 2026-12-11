import fs from 'node:fs';
import {performance} from 'node:perf_hooks';
const graph=JSON.parse(fs.readFileSync('work/nextgen-graph-input.json','utf8'));
const path='experiments/graph-kernel/target/wasm32-unknown-unknown/release/dermascan_graph_kernel.wasm';
const bytes=fs.readFileSync(path);const started=performance.now();
const {instance}=await WebAssembly.instantiate(bytes);const startup=performance.now()-started;const wasm=instance.exports;
function js(){const p=Int32Array.from({length:graph.n},(_,i)=>i);let count=graph.n;const find=a=>{while(p[a]!==a){p[a]=p[p[a]];a=p[a]}return a};for(const[a,b]of graph.edges){const x=find(a),y=find(b);if(x!==y){p[x]=y;count--}}return count}
function rust(){if(wasm.graph_init(graph.n)!==1)throw Error('init');for(const[a,b]of graph.edges)if(wasm.graph_link(a,b)!==1)throw Error('edge');return wasm.graph_count()}
const results={};for(const[name,fn]of[['javascript',js],['wasm_including_per_edge_transfer',rust]]){const samples=[];for(let i=0;i<100;i++){const start=performance.now();if(fn()!==graph.expected)throw Error('Differential mismatch');samples.push(performance.now()-start)}samples.sort((a,b)=>a-b);results[name]={p50_ms:samples[50],p95_ms:samples[95]}}
if(wasm.graph_init(1_000_001)!==0||wasm.graph_link(graph.n+1,0)!==0)throw Error('Invalid inputs accepted');
const result={observations:graph.n,edges:graph.edges.length,components:graph.expected,python_networkx_p50_ms:graph.python_median_ms,wasm_bytes:bytes.length,wasm_startup_ms:startup,wasm_memory_bytes:wasm.memory.buffer.byteLength,results,note:'Python NetworkX and JS union-find implement connectivity; JS vs WASM includes each edge crossing the boundary. Runtime differences and implementation differences are explicit.',production_wasm_retained:false,decision:'Use the JS Worker for layout; connectivity is not the measured interactive bottleneck. A microbenchmark win alone does not justify a second active kernel.'};
fs.writeFileSync('reports/verification/nextgen-wasm-benchmark.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));
