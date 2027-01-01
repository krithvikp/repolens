import { useCallback, useState } from "react";
import { fetchAnalysis } from "../api/client";
import type { AnalysisReport, AnalysisResponse } from "../api/types";
import { ErrorPanel, Loading, Notice } from "../components/Feedback";
import { usePageTitle } from "../hooks/usePageTitle";
import { useRequest } from "../hooks/useRequest";
import { formatAgo, formatDate, formatNumber } from "../lib/format";
import { comparisonPath, repositoryPath } from "../lib/repository";
import { Link } from "../lib/router";
import { ContributorsSection } from "./ContributorsSection";
import { DocumentationSection } from "./DocumentationSection";
import { HistorySection } from "./HistorySection";
import { MaintenanceSection } from "./MaintenanceSection";
import { OverviewSection } from "./OverviewSection";
import { RecommendationsSection } from "./RecommendationsSection";

export const SECTIONS = {
  "": "Overview",
  documentation: "Documentation",
  contributors: "Contributors",
  maintenance: "Maintenance",
  recommendations: "Recommendations",
  history: "History",
} as const;

export type Section = keyof typeof SECTIONS;

interface RepositoryPageProps {
  owner: string;
  name: string;
  section: Section;
}

export function RepositoryPage({ owner, name, section }: RepositoryPageProps) {
  // A new object for every attempt makes the request run again.
  const [attempt, setAttempt] = useState({ refresh: false });
  const request = useCallback(
    (signal: AbortSignal) => fetchAnalysis(owner, name, attempt.refresh, signal),
    [owner, name, attempt],
  );
  const state = useRequest(request);

  if (state.status === "loading") {
    return (
      <Loading title={`Analysing ${owner}/${name}`}>
        <p>Reading files, commits, issues and pull requests from GitHub.</p>
        <p>
          The first analysis of a repository can take a while, because GitHub may have to
          calculate its statistics.
        </p>
      </Loading>
    );
  }
  if (state.status === "error") {
    return (
      <ErrorPanel error={state.error} onRetry={() => setAttempt({ refresh: false })} />
    );
  }
  return (
    <Report
      response={state.data}
      section={section}
      refreshed={attempt.refresh}
      onRefresh={() => setAttempt({ refresh: true })}
    />
  );
}

interface ReportProps {
  response: AnalysisResponse;
  section: Section;
  refreshed: boolean;
  onRefresh: () => void;
}

function Report({ response, section, refreshed, onRefresh }: ReportProps) {
  const { report, cached, stale_reason } = response;
  return (
    <>
      <RepositoryHeader report={report} section={section} onRefresh={onRefresh} />
      {(stale_reason || (refreshed && cached) || report.repository.archived) && (
        <div className="mt-6 space-y-3">
          {stale_reason ? (
            <Notice>Showing an earlier report. {stale_reason}</Notice>
          ) : (
            refreshed &&
            cached && (
              <Notice>
                This repository was analysed a few minutes ago, so the saved report is
                shown.
              </Notice>
            )
          )}
          {report.repository.archived && (
            <Notice>The owner has archived this repository. It is read-only.</Notice>
          )}
        </div>
      )}
      <SectionNav report={report} section={section} />
      <div className="mt-8">
        {section === "" && <OverviewSection report={report} />}
        {section === "documentation" && <DocumentationSection report={report} />}
        {section === "contributors" && <ContributorsSection report={report} />}
        {section === "maintenance" && <MaintenanceSection report={report} />}
        {section === "recommendations" && <RecommendationsSection report={report} />}
        {section === "history" && <HistorySection history={response.history} />}
      </div>
    </>
  );
}

const UNKNOWN = "Unknown";

function RepositoryHeader({
  report,
  section,
  onRefresh,
}: {
  report: AnalysisReport;
  section: Section;
  onRefresh: () => void;
}) {
  const repository = report.repository;
  const fullName = `${repository.owner}/${repository.name}`;
  const heading = usePageTitle(section ? `${SECTIONS[section]}: ${fullName}` : fullName);
  const count = (value: number | null) =>
    value === null ? UNKNOWN : formatNumber(value);
  const facts: [string, string][] = [
    ["Language", repository.language ?? UNKNOWN],
    [
      "Licence",
      repository.licence
        ? (repository.licence.spdx_id ?? "Not recognised")
        : "None detected",
    ],
    ["Stars", formatNumber(repository.stars)],
    ["Forks", formatNumber(repository.forks)],
    ["Open issues", count(repository.open_issues)],
    ["Open pull requests", count(repository.open_pull_requests)],
    ["Contributors", count(repository.contributors)],
    ["Default branch", repository.default_branch],
    ["Created", formatDate(repository.created_at)],
    ["Last update", formatDate(repository.updated_at)],
  ];
  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-4">
        <div className="min-w-0 max-w-3xl">
          <h1 ref={heading} tabIndex={-1} className="text-3xl [overflow-wrap:anywhere]">
            <span className="font-normal text-muted">{repository.owner}/</span>
            {repository.name}
          </h1>
          <p className="mt-2 text-lg">
            {repository.description ?? (
              <span className="text-muted">This repository has no description.</span>
            )}
          </p>
          <p className="mt-2 flex flex-wrap gap-x-5">
            <a href={repository.url} className="link">
              View on GitHub
            </a>
            <Link href={comparisonPath(repository)} className="link">
              Compare with another
            </Link>
          </p>
        </div>
        <div className="text-sm sm:text-right">
          <button
            type="button"
            onClick={onRefresh}
            className="h-9 rounded border border-line-strong px-3 font-medium hover:bg-panel"
          >
            Analyse again
          </button>
          <p className="mt-2 text-muted">
            Analysed{" "}
            <time dateTime={report.generated_at}>
              {new Date(report.generated_at).toLocaleString("en-GB", {
                dateStyle: "medium",
                timeStyle: "short",
              })}
            </time>
          </p>
        </div>
      </div>
      <dl className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 rounded-md bg-panel p-4 sm:grid-cols-5 sm:p-5">
        {facts.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="font-medium [overflow-wrap:anywhere]">{value}</dd>
          </div>
        ))}
      </dl>
      {repository.pushed_at && (
        <p className="mt-3 text-sm text-muted">
          Last push to any branch: {formatAgo(repository.pushed_at)}.
          {repository.is_fork && " This repository is a fork."}
        </p>
      )}
    </div>
  );
}

function SectionNav({ report, section }: { report: AnalysisReport; section: Section }) {
  return (
    <nav aria-label="Report" className="mt-8 border-b border-line">
      <ul className="-mb-px flex flex-wrap gap-x-6">
        {(Object.keys(SECTIONS) as Section[]).map((key) => (
          <li key={key}>
            <Link
              href={repositoryPath(report.repository, key)}
              aria-current={key === section ? "page" : undefined}
              className="block border-b-2 border-transparent py-2.5 whitespace-nowrap text-muted hover:text-ink aria-[current]:border-accent aria-[current]:font-medium aria-[current]:text-ink"
            >
              {SECTIONS[key]}
              {key === "recommendations" && ` (${report.recommendations.length})`}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
