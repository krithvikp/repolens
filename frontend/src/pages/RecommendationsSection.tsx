import { useState } from "react";
import type { AnalysisReport, Priority, Recommendation } from "../api/types";
import { projectedScore } from "../lib/planner";
import { toMarkdown } from "../lib/markdown";

const PRIORITIES: Priority[] = ["high", "medium", "low"];
const PRIORITY_LABEL: Record<Priority, string> = {
  high: "High",
  medium: "Medium",
  low: "Low",
};

export function RecommendationsSection({ report }: { report: AnalysisReport }) {
  const [filter, setFilter] = useState<Priority | null>(null);
  const [planned, setPlanned] = useState<ReadonlySet<string>>(new Set());
  const all = report.recommendations;

  function toggle(id: string) {
    const next = new Set(planned);
    if (!next.delete(id)) next.add(id);
    setPlanned(next);
  }

  const shown = filter ? all.filter((item) => item.priority === filter) : all;
  const indicatorLabel = (id: string) =>
    report.indicators.find((indicator) => indicator.id === id)?.label ?? id;

  if (all.length === 0) {
    return (
      <p className="text-xl">
        Every check that could be assessed passed. There is nothing to recommend.
      </p>
    );
  }
  const filters: { key: Priority | null; label: string; count: number }[] = [
    { key: null, label: "All", count: all.length },
    ...PRIORITIES.map((key) => ({
      key,
      label: PRIORITY_LABEL[key],
      count: all.filter((item) => item.priority === key).length,
    })),
  ];
  return (
    <div>
      <p className="max-w-prose text-muted">
        Ordered by how much each could add to the overall score. You know the project
        best, so skip what does not fit.
      </p>
      {report.overall.score !== null && (
        <Plan
          now={report.overall.score}
          projected={projectedScore(report, planned)}
          count={planned.size}
          onClear={() => setPlanned(new Set())}
        />
      )}
      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        <div
          role="group"
          aria-label="Filter by priority"
          className="flex flex-wrap gap-2"
        >
          {filters.map(({ key, label, count }) => (
            <button
              key={label}
              type="button"
              aria-pressed={filter === key}
              disabled={count === 0}
              onClick={() => setFilter(key)}
              className="h-9 rounded border border-line-strong px-3 text-sm hover:bg-panel disabled:cursor-not-allowed disabled:opacity-50 aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-on-accent"
            >
              {label} ({count})
            </button>
          ))}
        </div>
        <CopyButton
          label={planned.size > 0 ? "Copy plan as Markdown" : "Copy as Markdown"}
          text={toMarkdown(
            `${report.repository.owner}/${report.repository.name}`,
            planned.size > 0 ? all.filter((item) => planned.has(item.id)) : shown,
          )}
        />
      </div>
      <ul className="mt-6 border-t border-line">
        {shown.map((item) => (
          <Item
            key={item.id}
            item={item}
            indicator={indicatorLabel(item.indicator)}
            planned={planned.has(item.id)}
            onPlan={() => toggle(item.id)}
          />
        ))}
      </ul>
    </div>
  );
}

interface PlanProps {
  now: number;
  projected: number | null;
  count: number;
  onClear: () => void;
}

/** Shows what the chosen fixes would do to the score, using the real scoring rules. */
function Plan({ now, projected, count, onClear }: PlanProps) {
  return (
    <section
      aria-label="Plan"
      className="sticky top-0 z-10 mt-5 flex min-h-16 flex-wrap items-center justify-between gap-x-6 gap-y-2 rounded-md border border-line bg-panel px-5 py-3"
    >
      <p role="status">
        {count === 0 ? (
          "Tick the fixes you plan to make, and see what they would do to the score."
        ) : (
          <>
            <span className="text-xl font-semibold tabular-nums">
              {now} to {projected}
            </span>{" "}
            <span className="text-muted">
              overall, if {count === 1 ? "this fix is" : `these ${count} fixes are`} fully
              met
            </span>
          </>
        )}
      </p>
      {count > 0 && (
        <button type="button" onClick={onClear} className="link text-sm">
          Clear plan
        </button>
      )}
    </section>
  );
}

function CopyButton({ label, text }: { label: string; text: string }) {
  // Remembers what was copied, so the label resets when the filter changes.
  const [result, setResult] = useState<{ text: string; ok: boolean }>();
  const current = result?.text === text ? result : undefined;

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setResult({ text, ok: true });
    } catch {
      setResult({ text, ok: false });
    }
  }
  return (
    <div className="flex items-center text-sm">
      <span role="status" className="text-muted">
        {current && (
          <span className="mr-3">
            {current.ok ? "Copied" : "The browser blocked copying"}
          </span>
        )}
      </span>
      <button
        type="button"
        onClick={() => void copy()}
        className="h-9 rounded border border-line-strong px-3 font-medium hover:bg-panel"
      >
        {label}
      </button>
    </div>
  );
}

interface ItemProps {
  item: Recommendation;
  indicator: string;
  planned: boolean;
  onPlan: () => void;
}

function Item({ item, indicator, planned, onPlan }: ItemProps) {
  return (
    <li className="grid gap-x-10 gap-y-3 border-b border-line py-6 md:grid-cols-[11rem_1fr]">
      <div className="text-sm">
        <p className="font-medium">{PRIORITY_LABEL[item.priority]} priority</p>
        <p className="text-muted">{indicator}</p>
        <label className="mt-3 flex w-fit cursor-pointer items-center gap-2 py-1">
          <input
            type="checkbox"
            checked={planned}
            onChange={onPlan}
            className="size-4 accent-accent"
          />
          Add to plan
          <span className="sr-only">: {item.title}</span>
        </label>
      </div>
      <div className="max-w-prose">
        <h2 className="text-xl">{item.title}</h2>
        <dl className="mt-3 space-y-3">
          <div>
            <dt className="font-medium">What was found</dt>
            <dd className="text-muted [overflow-wrap:anywhere]">{item.missing}</dd>
          </div>
          <div>
            <dt className="font-medium">Why it matters</dt>
            <dd className="text-muted">{item.why_it_matters}</dd>
          </div>
          <div>
            <dt className="font-medium">How to improve it</dt>
            <dd>
              <ul className="list-disc space-y-1 pl-5 text-muted">
                {item.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ul>
            </dd>
          </div>
        </dl>
        {item.learn_more_url && (
          <p className="mt-3">
            <a href={item.learn_more_url} className="link">
              Read the guide
              <span className="sr-only"> for “{item.title}”</span>
            </a>
          </p>
        )}
      </div>
    </li>
  );
}
