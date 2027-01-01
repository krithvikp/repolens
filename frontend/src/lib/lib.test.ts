import { describe, expect, it } from "vitest";
import type { AnalysisReport } from "../api/types";
import { report } from "../test/report";
import { formatAgo, formatPercent, formatPeriod } from "./format";
import { compareReports } from "./compare";
import { projectedScore, roundHalfToEven } from "./planner";
import { toMarkdown } from "./markdown";
import { parseRepository, repositoryPath } from "./repository";

describe("parseRepository", () => {
  const accepted = [
    "https://github.com/acme/widget",
    "http://www.github.com/acme/widget/",
    "https://github.com/acme/widget.git",
    "https://github.com/acme/widget/issues?q=open#top",
    "github.com/acme/widget",
    "git@github.com:acme/widget.git",
    " acme/widget ",
  ];
  for (const input of accepted) {
    it(`accepts ${input}`, () => {
      expect(parseRepository(input)).toEqual({ owner: "acme", name: "widget" });
    });
  }

  const rejected = [
    "",
    "widget",
    "https://github.com/acme",
    "https://gitlab.com/acme/widget",
    "https://github.com.evil.example/acme/widget",
    "https://evil.example/github.com/acme",
    "acme/..",
    "-acme/widget",
    "javascript:alert(1)",
  ];
  for (const input of rejected) {
    it(`rejects "${input}"`, () => {
      expect(parseRepository(input)).toEqual(null);
    });
  }
});

describe("formatting", () => {
  it("builds report paths", () => {
    const repository = { owner: "acme", name: "widget" };
    expect(repositoryPath(repository)).toBe("/r/acme/widget");
    expect(repositoryPath(repository, "maintenance")).toBe("/r/acme/widget/maintenance");
  });

  it("describes how long ago something was", () => {
    const now = Date.parse("2026-06-15T12:00:00Z");
    expect(formatAgo("2026-06-15T08:00:00Z", now)).toBe("today");
    expect(formatAgo("2026-06-14T08:00:00Z", now)).toBe("1 day ago");
    expect(formatAgo("2026-01-15T12:00:00Z", now)).toBe("5 months ago");
    expect(formatAgo("2020-06-15T12:00:00Z", now)).toBe("6 years ago");
  });

  it("does not round small shares to zero", () => {
    expect(formatPercent(0.004)).toBe("<1%");
    expect(formatPercent(0.756)).toBe("76%");
    expect(formatPercent(0)).toBe("0%");
  });

  it("shows period starts in UTC", () => {
    expect(formatPeriod("2026-05-01", "week")).toBe("1 May");
  });

  it("writes recommendations as a task list", () => {
    const text = toMarkdown("acme/widget", report.recommendations);
    expect(text).toContain("## Suggested improvements for acme/widget");
    expect(text).toContain("- [ ] **Publish a security policy** (high priority)");
    expect(text).toContain("  - Add SECURITY.md.");
  });
});

/** The same report with other points for some checks. */
function withPoints(points: Record<string, number | null>): AnalysisReport {
  return {
    ...report,
    indicators: report.indicators.map((indicator) => ({
      ...indicator,
      checks: indicator.checks.map((check) => ({
        ...check,
        points: points[check.id] ?? (check.id in points ? null : check.points),
      })),
    })),
  };
}

describe("projectedScore", () => {
  it("is the current score for an empty plan", () => {
    expect(projectedScore(report, new Set())).toBe(62);
  });
  it("gives planned checks full points and leaves unknown ones out", () => {
    expect(projectedScore(report, new Set(["security"]))).toBe(100);
  });
  it("does not invent a score", () => {
    const unscored = { ...report, overall: { ...report.overall, score: null } };
    expect(projectedScore(unscored, new Set(["security"]))).toBe(null);
  });
  it("rounds as the server does", () => {
    expect([0.5, 1.5, 2.5, 2.4, 2.6].map(roundHalfToEven)).toEqual([0, 2, 2, 2, 3]);
  });
});

describe("compareReports", () => {
  it("lists differences by their effect, with who leads", () => {
    const other = withPoints({ readme: 0, security: 8 });
    const { differences } = compareReports(report, other);
    expect(differences.map((d) => [d.id, Math.sign(d.lead)])).toEqual([
      ["readme", 1],
      ["security", -1],
    ]);
  });
  it("never counts an unknown result as a lead", () => {
    expect(compareReports(report, withPoints({ readme: null }))).toEqual({
      differences: [],
      notComparable: 1,
    });
  });
});
