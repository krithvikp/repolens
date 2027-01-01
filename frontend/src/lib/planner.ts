import type { AnalysisReport, Indicator } from "../api/types";

/**
 * The overall score if the chosen checks earned full points and nothing else changed.
 * Follows `backend/app/analysis/scoring.py`. Returns null if there is no score now.
 */
export function projectedScore(
  report: AnalysisReport,
  planned: ReadonlySet<string>,
): number | null {
  if (report.overall.score === null || planned.size === 0) return report.overall.score;
  let total = 0;
  let weight = 0;
  for (const indicator of report.indicators) {
    const score = projectedIndicator(indicator, planned);
    if (score === null) continue;
    total += score * indicator.weight;
    weight += indicator.weight;
  }
  return roundHalfToEven(total / weight);
}

function projectedIndicator(
  { score, checks }: Indicator,
  planned: ReadonlySet<string>,
): number | null {
  if (score === null || !checks.some((check) => planned.has(check.id))) return score;
  let earned = 0;
  let assessed = 0;
  for (const { id, points, max_points } of checks) {
    if (points === null) continue;
    earned += planned.has(id) ? max_points : points;
    assessed += max_points;
  }
  return roundHalfToEven((100 * earned) / assessed);
}

/** Rounds as Python does, so that projections agree with the server's scores. */
export function roundHalfToEven(value: number): number {
  const floor = Math.floor(value);
  const rest = value - floor;
  if (Math.abs(rest - 0.5) < 1e-9) return floor % 2 === 0 ? floor : floor + 1;
  return Math.round(value);
}
