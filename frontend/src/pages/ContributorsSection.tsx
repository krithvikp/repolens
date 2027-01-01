import type { AnalysisReport, ContributorAnalytics } from "../api/types";
import { ActivityChart, TrendChart } from "../components/LazyCharts";
import { Limitations, Unavailable } from "../components/Feedback";
import { formatNumber, formatPercent } from "../lib/format";

export function ContributorsSection({ report }: { report: AnalysisReport }) {
  const data = report.contributors;
  const limitations = report.indicators.find((i) => i.id === "contributors")?.limitations;
  const reason = (section: string) =>
    report.data_gaps.find((gap) => gap.section === section)?.reason ??
    "GitHub has no data for this repository.";
  return (
    <div className="space-y-10">
      {data.recent_authors !== null && (
        <p className="text-xl">
          {data.recent_authors_is_minimum && "At least "}
          {formatNumber(data.recent_authors)}{" "}
          {data.recent_authors === 1 ? "person has" : "people have"} committed to the
          default branch in the last 90 days.
        </p>
      )}
      <Distribution data={data} />
      <div className="grid gap-6 lg:grid-cols-2">
        {data.weekly_commits ? (
          <TrendChart
            title="Commits per week"
            label="Commits"
            note="Default branch, last 52 weeks, including bots."
            unit="week"
            points={data.weekly_commits}
          />
        ) : (
          <Missing title="Commits per week" reason={reason("Weekly commit statistics")} />
        )}
        {data.active_contributors ? (
          <TrendChart
            title="Active contributors per month"
            label="Contributors"
            note="People with at least one commit, from the 100 most active. Last 12 full months."
            unit="month"
            points={data.active_contributors}
          />
        ) : (
          <Missing
            title="Active contributors per month"
            reason={reason("Monthly contributor statistics")}
          />
        )}
        {data.pull_requests ? (
          <ActivityChart
            title="Pull requests"
            noun="pull requests"
            activity={data.pull_requests}
          />
        ) : (
          <Missing title="Pull requests" reason={reason("Pull requests")} />
        )}
        {data.issues ? (
          <ActivityChart title="Issues" noun="issues" activity={data.issues} />
        ) : (
          <Missing title="Issues" reason={reason("Recent issues")} />
        )}
      </div>
      {limitations && <Limitations items={limitations} />}
    </div>
  );
}

function Missing({ title, reason }: { title: string; reason: string }) {
  return (
    <section>
      <h2 className="mb-3 text-lg">{title}</h2>
      <Unavailable>{reason}</Unavailable>
    </section>
  );
}

function Distribution({ data }: { data: ContributorAnalytics }) {
  const people = data.top_contributors;
  if (people.length === 0) {
    return <Missing title="Who writes the code" reason={data.distribution_note} />;
  }
  const total =
    people.reduce((sum, person) => sum + person.contributions, 0) +
    data.other_contributions;
  const rows = people.map((person) => ({
    key: person.login,
    name: person.url ? (
      <a href={person.url} className="link">
        {person.login}
      </a>
    ) : (
      person.login
    ),
    commits: person.contributions,
  }));
  if (data.other_contributions > 0) {
    rows.push({
      key: " others",
      name: "Everyone else",
      commits: data.other_contributions,
    });
  }
  return (
    <section aria-labelledby="distribution-title">
      <h2 id="distribution-title" className="text-2xl">
        Who writes the code
      </h2>
      <p className="mt-1 text-muted">{data.distribution_note}</p>
      <table className="mt-4 w-full max-w-4xl">
        <thead className="sr-only">
          <tr>
            <th>Contributor</th>
            <th>Share</th>
            <th>Commits</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, name, commits }) => (
            <tr key={key}>
              <td className="w-px max-w-36 truncate py-1.5 pr-4 sm:max-w-60">{name}</td>
              <td className="py-1.5">
                <div className="flex items-center gap-3">
                  <div
                    className="h-4 min-w-0.5 rounded-r bg-series-1"
                    style={{ width: `${(85 * commits) / total}%` }}
                    aria-hidden="true"
                  />
                  <span className="tabular-nums">{formatPercent(commits / total)}</span>
                </div>
              </td>
              <td className="w-px py-1.5 pl-4 text-right whitespace-nowrap text-muted tabular-nums">
                {formatNumber(commits)}
                <span className="max-sm:sr-only">
                  {commits === 1 ? " commit" : " commits"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
