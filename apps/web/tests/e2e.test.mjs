import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import test from "node:test";

test("Phase 00 web foundation routes are present", () => {
  for (const route of ["app/page.tsx", "app/layout.tsx", "components/FoundationStatus.tsx"]) {
    assert.equal(existsSync(new URL(`../${route}`, import.meta.url)), true, route);
  }
});
