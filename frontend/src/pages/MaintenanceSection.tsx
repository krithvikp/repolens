import type { AnalysisReport, IssueFinding } from "../api/types";
import { Limitations } from "../components/Feedback";
import { formatAgo, formatDate, formatNumber } from "../lib/format";

export function MaintenanceSection({ report }: { report: AnalysisReport }) {
  const data = report.maintenance;
  const { reviews } = data;
  const releasesUnknown = report.data_gaps.some((gap) => gap.section === "Releases");
  const plural = (count: number, one: string, many: string) =>
    `${formatNumber(count)} ${count === 1 ? one : many}`;
  const facts: { label: string; value: string; note: string }[] = [
    {
      label: "Latest commit",
      value: data.last_commit_at ? formatAgo(data.last_commit_at) : "Unknown",
      note: data.last_commit_at
        ? `${formatDate(data.last_commit_at)}, on the default branch`
        : "No commit information was available",
    },
    {
      label: "Latest release",
      value: data.latest_release_at
        ? formatAgo(data.latest_release_at)
        : releasesUnknown
          ? "Unknown"
          : "None found",
      note:
        data.latest_release_tag ??
        (releasesUnknown
          ? "Release information was not available"
          : "The project has no GitHub releases"),
    },
    {
      label: "Typical time to close an issue",
      value:
        data.median_days_to_close === null
          ? "Unknown"
          : data.median_days_to_close < 1
            ? "Under a day"
            : `${formatNumber(Math.round(data.median_days_to_close))} days`,
      note:
        data.median_days_to_close === null
          ? "Too few closed issues to judge from"
          : `Median of ${data.closed_sample_size} recently opened issues that are now closed`,
    },
    {
      label: "Review comments",
      value: reviews
        ? `${reviews.is_minimum ? "At least " : ""}${formatNumber(reviews.comments)}`
        : "Unknown",
      note: reviews
        ? `From ${plural(reviews.reviewers, "person", "people")} on ${plural(reviews.pull_requests, "pull request", "pull requests")} in ${reviews.window_days} days`
        : "Review information was not available",
    },
  ];
  return (
    <div className="space-y-10">
      {data.observations.length > 0 && (
        <div className="max-w-prose space-y-2 text-lg">
          {data.observations.map((observation) => (
            <p key={observation}>{observation}</p>
          ))}
        </div>
      )}
      <dl className="grid gap-x-8 gap-y-6 border-y border-line py-6 sm:grid-cols-2 lg:grid-cols-4">
        {facts.map(({ label, value, note }) => (
          <div key={label}>
            <dt className="text-muted">{label}</dt>
            <dd className="mt-1 text-xl font-semibold">{value}</dd>
            <dd className="text-sm text-muted">{note}</dd>
          </div>
        ))}
      </dl>
      <Finding title="Unanswered issues" finding={data.unanswered} />
      <Finding title="Long-standing issues" finding={data.long_standing} />
      <Limitations items={data.limitations} />
    </div>
  );
}

function Finding({ title, finding }: { title: string; finding: IssueFinding }) {
  const { count, is_minimum, examples, explanation } = finding;
  return (
    <section>
      <h2 className="text-2xl">
        {title}
        {count !== null && `: ${is_minimum ? "at least " : ""}${formatNumber(count)}`}
      </h2>
      <p className="mt-1 max-w-prose text-muted">{explanation}</p>
      {examples.length > 0 && (
        <>
          <ul className="mt-4 border-t border-line">
            {examples.map((issue) => (
              <li
                key={issue.number}
                className="flex flex-wrap justify-between gap-x-6 border-b border-line py-2.5"
              >
                <a href={issue.url} className="link min-w-0 [overflow-wrap:anywhere]">
                  #{issue.number} {issue.title}
                </a>
                <span className="text-muted">Opened {formatAgo(issue.created_at)}</span>
              </li>
            ))}
          </ul>
          {count !== null && count > examples.length && (
            <p className="mt-2 text-sm text-muted">
              Showing the {examples.length} oldest.
            </p>
          )}
        </>
      )}
    </section>
  );
}
