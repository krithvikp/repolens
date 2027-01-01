import type { AnalysisReport, Check } from "../api/types";

export interface Difference {
  id: string;
  label: string;
  first: Check;
  second: Check;
  /** Points towards the overall score. Positive when the first repository leads. */
  lead: number;
}

export interface Comparison {
  /** Checks that both were scored on with different results, largest effect first. */
  differences: Difference[];
  /** Checks that could be scored for only one of the two. */
  notComparable: number;
}

/** Compares two reports check by check. What is unknown for either is never a lead. */
export function compareReports(
  first: AnalysisReport,
  second: AnalysisReport,
): Comparison {
  const others = new Map(
    second.indicators.flatMap((i) => i.checks.map((check) => [check.id, check])),
  );
  const totalWeight = first.indicators.reduce((sum, i) => sum + i.weight, 0);
  const differences: Difference[] = [];
  let notComparable = 0;
  for (const indicator of first.indicators) {
    for (const check of indicator.checks) {
      const other = others.get(check.id);
      if (!other) continue;
      if (check.points === null || other.points === null) {
        if (check.points !== other.points) notComparable += 1;
      } else if (check.points !== other.points) {
        differences.push({
          id: check.id,
          label: check.label,
          first: check,
          second: other,
          lead: ((check.points - other.points) * indicator.weight) / totalWeight,
        });
      }
    }
  }
  differences.sort((a, b) => Math.abs(b.lead) - Math.abs(a.lead));
  return { differences, notComparable };
}
