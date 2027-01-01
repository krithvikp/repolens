import type { AnalysisResponse } from "../api/types";
import { ScoreChart } from "../components/LazyCharts";
import { formatDate, formatPoints } from "../lib/format";

type HistoryPoint = AnalysisResponse["history"][number];

export function HistorySection({ history }: { history: HistoryPoint[] }) {
  const first = history[0];
  const latest = history.at(-1);
  if (!first || !latest) {
    return (
      <p className="max-w-prose text-xl">
        There is no history yet. A score is recorded once GitHub has provided all its
        statistics, so analyse the repository again in a few minutes.
      </p>
    );
  }
  const scored = history.filter((point) => point.score !== null);
  // Newest first, each with the score it replaced.
  const steps = history
    .map((point, index) => ({ point, previous: history[index - 1] }))
    .filter(({ point, previous }) => !previous || changed(point, previous))
    .reverse();
  return (
    <div className="space-y-10">
      <p className="max-w-prose text-muted">
        RepoLens records a score whenever someone asks for a new report. It shows which
        checks moved the score, so you can see what a change to the repository achieved.
        Scores from before a change to the scoring rules are left out.
      </p>
      {scored.length > 1 && (
        <ScoreChart
          points={scored.map(({ generated_at, score }) => ({
            time: Date.parse(generated_at),
            score: score ?? 0,
          }))}
        />
      )}
      <section aria-labelledby="changes-title">
        <h2 id="changes-title" className="text-2xl">
          What changed
        </h2>
        {history.length === 1 && (
          <p className="mt-2 text-muted">
            This is the first record. Changes will appear here after the next analysis.
          </p>
        )}
        <ol className="mt-4 border-t border-line">
          {steps.map(({ point, previous }) => (
            <Step key={point.generated_at} point={point} previous={previous} />
          ))}
        </ol>
      </section>
    </div>
  );
}

function changed(point: HistoryPoint, previous: HistoryPoint): boolean {
  return point.changes.length > 0 || point.score !== previous.score;
}

function Step({ point, previous }: { point: HistoryPoint; previous?: HistoryPoint }) {
  const score = point.score ?? "Not scored";
  const difference =
    previous && previous.score !== null && point.score !== null
      ? point.score - previous.score
      : null;
  return (
    <li className="grid gap-x-10 gap-y-3 border-b border-line py-5 md:grid-cols-[11rem_1fr]">
      <div>
        <p className="font-medium">
          <time dateTime={point.generated_at}>{formatDate(point.generated_at)}</time>
        </p>
        <p className="text-muted">
          <span className="text-xl font-semibold text-ink tabular-nums">{score}</span>{" "}
          {difference === null
            ? !previous && "first record"
            : difference === 0
              ? "no change overall"
              : `${difference > 0 ? "up" : "down"} ${Math.abs(difference)}`}
        </p>
      </div>
      <ul className="space-y-3">
        {point.changes.map((change) => (
          <li key={change.id}>
            <p className="font-medium">
              {change.label}{" "}
              <span className="font-normal text-muted tabular-nums">
                {describe(change)}
              </span>
            </p>
            <p className="text-muted [overflow-wrap:anywhere]">{change.detail}</p>
          </li>
        ))}
      </ul>
    </li>
  );
}

function describe({ before, after, max_points }: HistoryPoint["changes"][number]) {
  if (before === null) return `now scored: ${formatPoints(after)} of ${max_points}`;
  if (after === null) return `no longer scored, was ${formatPoints(before)}`;
  return `${formatPoints(before)} to ${formatPoints(after)} of ${max_points} points`;
}
