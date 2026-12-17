import type { ValidationReport, Violation } from "../api/types";

export const TIER_NAMES: Record<number, string> = { 0: "references", 1: "geometry", 2: "budget" };

/** One readable line of a violation; the validator message already gives its entry, steps and values. */
export function violationLine(violation: Violation): string {
  return `[${TIER_NAMES[violation.tier] ?? violation.tier}] ${violation.rule} · ${violation.element}: ${violation.message}`;
}

/** Rejections (tiers 0 and 1) and flags (tier 2) of a report as readable lines. */
export function validationLines(report: ValidationReport): { rejections: string[]; flags: string[] } {
  return {
    rejections: report.violations.filter((violation) => violation.tier < 2).map(violationLine),
    flags: report.violations.filter((violation) => violation.tier === 2).map(violationLine),
  };
}
