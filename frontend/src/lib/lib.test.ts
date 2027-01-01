import { describe, expect, it } from "vitest";
import { report } from "../test/report";
import { formatAgo, formatPercent, formatPeriod } from "./format";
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
