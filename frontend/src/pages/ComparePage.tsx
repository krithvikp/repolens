import { useCallback, useId, useState, type FormEvent } from "react";
import { ApiError, fetchAnalysis } from "../api/client";
import type { AnalysisReport, AnalysisResponse, Indicator } from "../api/types";
import { ErrorPanel, Loading, Notice } from "../components/Feedback";
import { CheckStrip, StatusIcon, StripLegend } from "../components/Status";
import { usePageTitle } from "../hooks/usePageTitle";
import { useRequest } from "../hooks/useRequest";
import { compareReports, type Difference } from "../lib/compare";
import {
  comparisonPath,
  parseRepository,
  repositoryPath,
  type RepositoryName,
} from "../lib/repository";
import { Link, navigate } from "../lib/router";

const fullName = ({ owner, name }: RepositoryName) => `${owner}/${name}`;

interface ComparePageProps {
  first?: RepositoryName;
  second?: RepositoryName;
}

export function ComparePage({ first, second }: ComparePageProps) {
  const title =
    first && second ? `${fullName(first)} and ${fullName(second)}` : "Compare";
  const heading = usePageTitle(title);
  return (
    <div>
      <h1 ref={heading} tabIndex={-1} className="text-3xl">
        Compare two repositories
      </h1>
      <p className="mt-2 max-w-prose text-muted">
        See where each one does better, and the evidence for it.
      </p>
      <CompareForm
        first={first ? fullName(first) : ""}
        second={second ? fullName(second) : ""}
      />
      {first && second && (
        <div className="mt-10">
          <Result
            first={first.owner}
            firstName={first.name}
            second={second.owner}
            secondName={second.name}
          />
        </div>
      )}
    </div>
  );
}

function CompareForm({ first, second }: { first: string; second: string }) {
  const id = useId();
  const [values, setValues] = useState([first, second]);
  const [problem, setProblem] = useState<string>();

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const [a, b] = values.map(parseRepository);
    if (!a || !b) {
      setProblem("Enter two repositories, each as owner/repository or a GitHub address.");
    } else if (fullName(a).toLowerCase() === fullName(b).toLowerCase()) {
      setProblem("Choose two different repositories.");
    } else {
      setProblem(undefined);
      navigate(comparisonPath(a, b));
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="mt-6 max-w-3xl">
      <div className="grid items-end gap-3 sm:grid-cols-[1fr_1fr_auto]">
        {["First repository", "Second repository"].map((label, index) => (
          <div key={label}>
            <label htmlFor={`${id}-${index}`} className="mb-1 block font-medium">
              {label}
            </label>
            <input
              id={`${id}-${index}`}
              value={values[index]}
              onChange={(event) => {
                setValues(values.with(index, event.target.value));
                setProblem(undefined);
              }}
              placeholder="owner/repository"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              aria-describedby={problem ? `${id}-problem` : undefined}
              className="h-11 w-full rounded border border-line-strong bg-page px-3 placeholder:text-muted"
            />
          </div>
        ))}
        <button
          type="submit"
          className="h-11 rounded bg-accent px-5 font-medium text-on-accent hover:bg-accent-strong"
        >
          Compare
        </button>
      </div>
      {problem && (
        <p id={`${id}-problem`} role="alert" className="mt-2 text-sm text-bad">
          {problem}
        </p>
      )}
    </form>
  );
}

/** Names the repository that failed, as two are loaded at once. */
async function load(
  owner: string,
  name: string,
  signal: AbortSignal,
): Promise<AnalysisResponse> {
  try {
    return await fetchAnalysis(owner, name, false, signal);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    throw new ApiError(error.code, `${owner}/${name}: ${error.message}`, error.retryAt);
  }
}

interface ResultProps {
  first: string;
  firstName: string;
  second: string;
  secondName: string;
}

function Result({ first, firstName, second, secondName }: ResultProps) {
  const [attempt, setAttempt] = useState(0);
  const request = useCallback(
    (signal: AbortSignal) => {
      void attempt; // A new attempt makes the request run again.
      return Promise.all([
        load(first, firstName, signal),
        load(second, secondName, signal),
      ]);
    },
    [first, firstName, second, secondName, attempt],
  );
  const state = useRequest(request);
  if (state.status === "loading") {
    return (
      <Loading title={`Analysing ${first}/${firstName} and ${second}/${secondName}`}>
        <p>Repositories that were not analysed recently can take a while.</p>
      </Loading>
    );
  }
  if (state.status === "error") {
    return (
      <ErrorPanel
        as="h2"
        error={state.error}
        onRetry={() => setAttempt((count) => count + 1)}
      />
    );
  }
  const [a, b] = state.data;
  return (
    <>
      {[a, b].map(
        ({ report, stale_reason }) =>
          stale_reason && (
            <div key={report.repository.url} className="mb-6">
              <Notice>
                {fullName(report.repository)}: showing an earlier report. {stale_reason}
              </Notice>
            </div>
          ),
      )}
      <Comparison first={a.report} second={b.report} />
    </>
  );
}

function Comparison({
  first,
  second,
}: {
  first: AnalysisReport;
  second: AnalysisReport;
}) {
  const { differences, notComparable } = compareReports(first, second);
  const names = [fullName(first.repository), fullName(second.repository)] as const;
  return (
    <div className="space-y-12">
      <section aria-labelledby="scores-title">
        <h2 id="scores-title" className="text-2xl">
          Scores side by side
        </h2>
        <div className="mt-4">
          <table className="w-full table-fixed text-left">
            <thead>
              <tr className="border-b border-line-strong align-bottom">
                <th scope="col" className="w-[36%] py-3 font-medium sm:w-48">
                  Indicator
                </th>
                {[first, second].map((report, index) => (
                  <th key={index} scope="col" className="py-3 pl-3 font-medium sm:pl-6">
                    <Link
                      href={repositoryPath(report.repository)}
                      className="link [overflow-wrap:anywhere]"
                    >
                      {names[index]}
                    </Link>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-line align-top">
                <th scope="row" className="py-4 font-medium">
                  Overall
                </th>
                {[first, second].map(({ overall }, index) => (
                  <td key={index} className="py-4 pl-3 sm:pl-6">
                    <span className="text-3xl font-semibold tabular-nums">
                      {overall.score ?? "Not scored"}
                    </span>
                    <span className="block text-sm text-muted">
                      from {overall.scored_indicators} of {overall.total_indicators}{" "}
                      indicators
                    </span>
                  </td>
                ))}
              </tr>
              {first.indicators.map((indicator) => (
                <tr key={indicator.id} className="border-b border-line">
                  <th scope="row" className="py-3 font-medium">
                    {indicator.label}
                  </th>
                  <Score indicator={indicator} />
                  <Score
                    indicator={second.indicators.find((i) => i.id === indicator.id)}
                  />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-4 max-sm:hidden">
          <StripLegend />
        </div>
        {first.overall.scored_indicators !== second.overall.scored_indicators && (
          <p className="mt-4 max-w-prose">
            The overall scores are based on a different number of indicators, so compare
            the indicators instead.
          </p>
        )}
      </section>

      <div className="grid gap-x-12 gap-y-12 lg:grid-cols-2">
        <Leads
          name={names[0]}
          other={names[1]}
          items={differences.filter((item) => item.lead > 0)}
          pick={(item) => [item.first, item.second]}
        />
        <Leads
          name={names[1]}
          other={names[0]}
          items={differences.filter((item) => item.lead < 0)}
          pick={(item) => [item.second, item.first]}
        />
      </div>

      <p className="max-w-prose text-muted">
        {notComparable > 0 &&
          `${notComparable} ${notComparable === 1 ? "check" : "checks"} could be scored for only one of the two, so ${notComparable === 1 ? "it is" : "they are"} not listed. `}
        A higher score means more visible signs of good practice. It does not say which
        project is better for you.
      </p>
    </div>
  );
}

function Score({ indicator }: { indicator: Indicator | undefined }) {
  return (
    <td className="py-3 pl-3 sm:pl-6">
      {indicator && (
        <div className="items-center gap-3 sm:grid sm:grid-cols-[6rem_1fr]">
          <span className={indicator.score === null ? "text-muted" : "font-semibold"}>
            {indicator.score ?? "Not scored"}
          </span>
          {/* Too narrow to read on a phone, where the scores have to do. */}
          <div className="max-sm:hidden">
            <CheckStrip checks={indicator.checks} />
          </div>
        </div>
      )}
    </td>
  );
}

interface LeadsProps {
  name: string;
  other: string;
  items: Difference[];
  /** The leader's check, then the other's. */
  pick: (item: Difference) => [Difference["first"], Difference["first"]];
}

function Leads({ name, other, items, pick }: LeadsProps) {
  return (
    <section>
      <h2 className="text-xl [overflow-wrap:anywhere]">Where {name} does better</h2>
      {items.length === 0 ? (
        <p className="mt-2 text-muted">Nowhere, among the checks both were scored on.</p>
      ) : (
        <ul className="mt-3 border-t border-line">
          {items.map((item) => (
            <li key={item.id} className="border-b border-line py-4">
              <h3 className="font-medium">{item.label}</h3>
              <dl className="mt-1 space-y-1">
                {pick(item).map((check, index) => (
                  <div key={index} className="flex gap-2 text-muted">
                    <StatusIcon status={check.status} />
                    <div className="min-w-0 [overflow-wrap:anywhere]">
                      <dt className="inline text-ink">{index === 0 ? name : other}: </dt>
                      <dd className="inline">{check.detail}</dd>
                    </div>
                  </div>
                ))}
              </dl>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
