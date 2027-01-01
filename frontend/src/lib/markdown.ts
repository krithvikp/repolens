import type { Recommendation } from "../api/types";

/** Recommendations as a Markdown task list, for pasting into a GitHub issue. */
export function toMarkdown(repository: string, items: Recommendation[]): string {
  const sections = items.map((item) =>
    [
      `- [ ] **${item.title}** (${item.priority} priority)`,
      `  ${item.missing} ${item.why_it_matters}`,
      ...item.steps.map((step) => `  - ${step}`),
    ].join("\n"),
  );
  return [`## Suggested improvements for ${repository}`, ...sections].join("\n\n") + "\n";
}
