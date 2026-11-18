// Spielt die Python-Spuren mit dem Simulationskern aus q-core.html nach.
import fs from "node:fs";
import vm from "node:vm";

const [tracePath, htmlPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, "utf8");
const core = html.match(/<script id="qcore-core">([\s\S]*?)<\/script>/)[1];
const data = JSON.parse(html.match(/const QDATA = (\{[\s\S]*?\});\n/)[1]);
const ctx = { module: { exports: {} } };
vm.runInNewContext(core, ctx);
const { Sim, think, buildTable, RULES } = ctx.module.exports;
const table = buildTable(data.ep500);

let failed = 0;
for (const c of JSON.parse(fs.readFileSync(tracePath, "utf8"))) {
  const sim = new Sim(0, [0, 0, 0, 0]);
  let ties = 0, bad = null;
  c.steps.forEach((s, t) => {
    if (bad) return;
    const obs = sim.observe();
    let a;
    if (c.kind === "agent") {
      const th = think(table, obs, () => 0.5);
      if (th.tie) { ties++; a = s.a; } else a = th.action;
      if (th.tie !== s.tie) bad = `t=${t}: Gleichstand JS ${th.tie} / Python ${s.tie}`;
    } else a = RULES[c.kind] ? RULES[c.kind](obs) : (c.kind === "switch" ? 1 : 0);
    if (!bad && a !== s.a) bad = `t=${t}: Aktion JS ${a} / Python ${s.a}`;
    sim.step(a, s.arr);
    const same = sim.queues().join() === s.q.join() && sim.totalWait === s.tw && sim.guard === s.g && sim.greenAxis === s.ax;
    if (!bad && !same) bad = `t=${t}: Zustand weicht ab (JS ${sim.queues()} ${sim.totalWait} / Py ${s.q} ${s.tw})`;
  });
  if (bad) failed++;
  console.log(`${bad ? "FEHLER" : "ok    "} ${c.name.padEnd(26)} ${c.steps.length} s, Wartezeit ${sim.totalWait}, Eingriffe ${sim.guard}, Gleichstände ${ties}${bad ? " · " + bad : ""}`);
}
process.exit(failed ? 1 : 0);
