// node arc-loop/dashboard/goalseek.test.mjs  — parity with the Python engine via tests/fixture.json
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
const here = dirname(fileURLToPath(import.meta.url));
// goalseek.js is a browser-first UMD; load it the way a <script> tag would.
const src = readFileSync(join(here, "goalseek.js"), "utf8");
const mod = { exports: {} };
new Function("module", "exports", src)(mod, mod.exports);
const gs = mod.exports;
const fx = JSON.parse(readFileSync(join(here, "..", "engine", "tests", "fixture.json"), "utf8"));
let failures = 0;
const close = (a, b, eps) => Math.abs(a - b) <= eps * Math.max(1, Math.abs(b));
for (const c of fx.cases) {
  const sim = gs.simulate(c.model, c.params);
  const got = sim.metric(c.metric);
  if (!close(got, c.expected_metric, 1e-9)) { failures++; console.error("metric mismatch", c, got); }
  if (c.solve) {
    const r = gs.goalSeek(c.model, c.params, c.solve, c.metric, c.target);
    if (r.feasible !== c.expected_feasible) { failures++; console.error("feasible mismatch", c, r); }
    if (r.feasible && !close(r.solution, c.expected_solution, 1e-6)) { failures++; console.error("solution mismatch", c, r.solution); }
  }
}
console.log(failures ? `FAIL ${failures}` : `OK ${fx.cases.length} parity cases`);
process.exit(failures ? 1 : 0);
