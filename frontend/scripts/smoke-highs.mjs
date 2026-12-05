import assert from "node:assert/strict";
import { existsSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import loadHighs from "highs";

const wasmPath = fileURLToPath(new URL("../dist/solver-assets/highs.wasm", import.meta.url));
assert.ok(existsSync(wasmPath), "PWA build must publish the HiGHS WASM asset");
assert.ok(statSync(wasmPath).size > 100_000, "HiGHS WASM asset must not be empty or truncated");

const highs = await loadHighs();
const problem = `Maximize
 objective: 3 x + 2 y
Subject To
 capacity: x + y <= 4
 x_cap: x <= 2
 y_cap: y <= 3
Bounds
 x >= 0
 y >= 0
End`;
const result = highs.solve(problem, { output_flag: false });
assert.equal(String(result.Status).toLowerCase(), "optimal");
assert.ok(Math.abs(result.Columns.x.Primal - 2) < 1e-8);
assert.ok(Math.abs(result.Columns.y.Primal - 2) < 1e-8);
assert.ok(Math.abs(result.ObjectiveValue - 10) < 1e-8);
process.stdout.write("HiGHS WASM smoke test passed: x=2, y=2, objective=10\n");
