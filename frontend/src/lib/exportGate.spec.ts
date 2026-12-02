import { describe, expect, it } from "vitest";

import type { FactCheckReport } from "../api/types";
import { exportEnabled, unsupportedClaimCount } from "./exportGate";

function report(partial: Partial<FactCheckReport> = {}): FactCheckReport {
  return {
    claims: [],
    summary: { supported: 2, derived: 0, unsupported: 0 },
    repaired: false,
    acknowledged_at: null,
    ...partial,
  };
}

const base = {
  hasOptimized: true,
  factCheck: report(),
  running: false,
  exporting: false,
};

describe("export gate", () => {
  it("requires an optimized resume", () => {
    expect(
      exportEnabled({
        ...base,
        hasOptimized: false,
        factCheck: report({ acknowledged_at: "2026-12-02T00:00:00Z" }),
      }),
    ).toBe(false);
  });

  it("requires a fact check", () => {
    expect(exportEnabled({ ...base, factCheck: null })).toBe(false);
  });

  it("blocks unacknowledged unsupported claims", () => {
    const factCheck = report({
      summary: { supported: 1, derived: 0, unsupported: 2 },
    });
    expect(exportEnabled({ ...base, factCheck })).toBe(false);
  });

  it("allows acknowledged unsupported claims", () => {
    const factCheck = report({
      summary: { supported: 1, derived: 0, unsupported: 2 },
      acknowledged_at: "2026-12-02T00:00:00Z",
    });
    expect(exportEnabled({ ...base, factCheck })).toBe(true);
  });

  it("allows zero unsupported claims without acknowledgment", () => {
    expect(exportEnabled({ ...base, factCheck: report() })).toBe(true);
  });

  it("blocks while an LLM action or export is running", () => {
    expect(exportEnabled({ ...base, running: true })).toBe(false);
    expect(exportEnabled({ ...base, exporting: true })).toBe(false);
  });

  it("falls back to the claims list when a summary count is missing", () => {
    const factCheck = {
      ...report(),
      claims: [
        {
          claim: "无出处的内容",
          section: "experience",
          status: "unsupported",
          evidence: "",
          note: "",
        },
      ],
      summary: {},
    } as unknown as FactCheckReport;
    expect(unsupportedClaimCount(factCheck)).toBe(1);
  });
});
