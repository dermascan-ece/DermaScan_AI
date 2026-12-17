import { execFile } from "node:child_process";
import { promisify } from "node:util";
import fs from "node:fs/promises";
import path from "node:path";
const run = promisify(execFile),
  cli = process.argv[2],
  base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8535";
if (!cli || !/^http:\/\/127\.0\.0\.1:\d+$/.test(base))
  throw Error("Provide Lighthouse CLI and a loopback URL");
const directory = path.resolve(
  process.env.DERMASCAN_LIGHTHOUSE_OUTPUT ?? "../../reports/verification/lighthouse-advanced",
);
await fs.mkdir(directory, { recursive: true });
const routes = [


  "/universe/",


  "/evaluation/",
  "/pipeline/",

];
const results = [];
for (let page = 0; page < routes.length; page++) {
  for (let repetition = 0; repetition < 3; repetition++) {
    const output = path.join(
      directory,
      "page-" + page + "-run-" + repetition + ".json",
    );
    const start = performance.now();
    try {
      await run(
        process.execPath,
        [
          cli,
          base + routes[page] + "?mode=synthetic",
          "--quiet",
          ...(process.env.DERMASCAN_BLOCK_EXTERNAL_INJECTION === "1" ? ["--blocked-url-patterns=*kaspersky-labs.com*"] : []),
          "--chrome-flags=--headless=new",
          "--only-categories=performance,accessibility",
          "--output=json",
          "--output-path=" + output,
        ],
        {
          timeout: 120000,
          maxBuffer: 2e6,
          env: {
            ...process.env,
            CHROME_PATH:
              "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
          },
        },
      );
      const report = JSON.parse(await fs.readFile(output, "utf8"));
      if (report.runtimeError) throw Error(report.runtimeError.message);
      const audit = (key) => report.audits[key]?.numericValue ?? null;
      const network = report.audits["network-requests"]?.details?.items ?? [];
      results.push({
        route: routes[page],
        repetition,
        status: "measured",
        lighthouse_version: report.lighthouseVersion,
        performance: 100 * report.categories.performance.score,
        accessibility: 100 * report.categories.accessibility.score,
        lcp_ms: audit("largest-contentful-paint"),
        cls: audit("cumulative-layout-shift"),
        tbt_ms: audit("total-blocking-time"),
        fcp_ms: audit("first-contentful-paint"),
        interactive_ms: audit("interactive"),
        speed_index_ms: audit("speed-index"),
        transfer_bytes: audit("total-byte-weight"),
        script_transfer_bytes: network
          .filter((r) => r.resourceType === "Script")
          .reduce((n, r) => n + (r.transferSize ?? 0), 0),
        network_requests: network.length,
        wall_ms: performance.now() - start,
        failed_accessibility: Object.entries(report.audits)
          .filter(
            ([, a]) =>
              a.score === 0 &&
              report.categories.accessibility.auditRefs.some(
                (r) => r.id === a.id,
              ),
          )
          .map(([id]) => id),
      });
    } catch (error) {
      results.push({
        route: routes[page],
        repetition,
        status: "failed",
        reason: error.message.slice(0, 500),
      });
    }
    await fs.writeFile(
      path.join(directory, "summary.json"),
      JSON.stringify(
        {
          profile:
            "Lighthouse default mobile throttling, system Chrome, three sequential repetitions per synthetic workspace",
          results,
          complete: results.length === routes.length * 3,
        },
        null,
        2,
      ),
    );
    console.log(
      routes[page],
      repetition,
      results.at(-1).status,
      results.at(-1).performance ?? "",
    );
  }
}
