import path from "node:path";
const tools=path.resolve(process.env.DERMASCAN_MUTATION_TOOLS??"../../../../work/stryker-tools");
export default {
  testRunner:"vitest",
  plugins:[path.join(tools,"node_modules/@stryker-mutator/vitest-runner/dist/src/index.js")],
  mutate:["src/lib/graph.ts","src/lib/scientific-display.ts","src/lib/contracts.ts"],
  reporters:["clear-text","json"],
  jsonReporter:{fileName:"../../reports/verification/advanced-stryker.json"},
  coverageAnalysis:"perTest",
  concurrency:2,
  timeoutMS:10000,
  timeoutFactor:2,
  thresholds:{high:90,low:70,break:0},
  vitest:{configFile:"vitest.config.ts"},
  tempDirName:".runtime/stryker-sandbox",
  cleanTempDir:true,
};
