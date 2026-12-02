import type { FactCheckReport } from "../api/types";

export interface ExportGateInput {
  hasOptimized: boolean;
  factCheck: FactCheckReport | null;
  /** Any in-flight LLM action (fact check, rewrite, edit, acknowledge). */
  running: boolean;
  exporting: boolean;
}

export function unsupportedClaimCount(
  factCheck: FactCheckReport | null,
): number {
  if (!factCheck) return 0;
  const summary = factCheck.summary ?? {};
  if (typeof summary.unsupported === "number") {
    return summary.unsupported;
  }
  return (factCheck.claims ?? []).filter(
    (claim) => claim.status === "unsupported",
  ).length;
}

/**
 * Mirror of the server-side export gate for button state only.
 *
 * The server remains the final authority; this predicate exists so the UI
 * disables export for the same reasons: no optimized resume, no fact check,
 * unacknowledged unsupported claims, or an in-flight action.
 */
export function exportEnabled(input: ExportGateInput): boolean {
  const { hasOptimized, factCheck, running, exporting } = input;
  if (!hasOptimized || !factCheck || running || exporting) return false;
  return Boolean(factCheck.acknowledged_at) || unsupportedClaimCount(factCheck) === 0;
}
