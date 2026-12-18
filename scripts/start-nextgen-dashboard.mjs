import { spawn } from "node:child_process";
import http from "node:http";
import { stat, unlink } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const port = Number(process.env.DERMASCAN_PORT ?? 8580);
if (!Number.isInteger(port) || port < 1024 || port > 65535) {
  throw new Error("DERMASCAN_PORT must be an integer between 1024 and 65535");
}

const url = `http://127.0.0.1:${port}/`;

function ready() {
  return new Promise((resolve) => {
    const request = http.get(url, (response) => {
      response.resume();
      resolve(response.statusCode !== undefined && response.statusCode < 500);
    });
    request.setTimeout(800, () => { request.destroy(); resolve(false); });
    request.on("error", () => resolve(false));
  });
}

async function clearStaleLock() {
  const lock = fileURLToPath(new URL("../apps/research-dashboard/.next/dev/lock", import.meta.url));
  try {
    const info = await stat(lock);
    if (Date.now() - info.mtimeMs < 10_000 || (await ready())) return;
    await unlink(lock);
    console.warn(`Verrou Next.js périmé supprimé : ${lock}`);
  } catch (error) {
    if (error?.code !== "ENOENT") console.warn("Impossible de vérifier le verrou Next.js", error);
  }
}

await clearStaleLock();
const app = spawn("npm", ["run", "dev", "--", "--port", String(port)], {
  cwd: new URL("../apps/research-dashboard/", import.meta.url),
  stdio: "inherit",
  shell: process.platform === "win32",
});

let opened = false;
for (let attempt = 0; attempt < 40 && app.exitCode === null; attempt += 1) {
  if (await ready()) {
    opened = true;
    console.log(`DermaScanAI prêt : ${url}`);
    break;
  }
  await new Promise((resolve) => setTimeout(resolve, 500));
}
if (!opened) {
  app.kill();
  throw new Error(`Le serveur n'a pas répondu après 20 secondes : ${url}`);
}

function stop() {
  if (app.exitCode === null) app.kill("SIGINT");
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
app.on("exit", (code, signal) => {
  console.log(`Serveur arrêté (${code ?? signal ?? "inconnu"}).`);
  process.exit(code ?? 0);
});
