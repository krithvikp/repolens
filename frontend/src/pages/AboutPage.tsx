import { useCallback, useState } from "react";
import { fetchMethodology } from "../api/client";
import type { Methodology } from "../api/types";
import { ErrorPanel, Loading } from "../components/Feedback";
import { usePageTitle } from "../hooks/usePageTitle";
import { useRequest } from "../hooks/useRequest";

export function AboutPage() {
  const heading = usePageTitle("How scoring works");
  const [attempt, setAttempt] = useState(0);
  const request = useCallback(
    (signal: AbortSignal) => fetchMethodology(signal),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- a new attempt reruns it
    [attempt],
  );
  const state = useRequest(request);
  return (
    <div>
      <h1 ref={heading} tabIndex={-1} className="text-4xl tracking-tight">
        How scoring works
      </h1>
      <div className="mt-4 max-w-prose space-y-3 text-lg text-muted">
        <p>
          RepoLens is an open-source tool that examines public GitHub repositories. It
          reads the GitHub API, applies the fixed rules on this page and shows what it
          found.
        </p>
        <p>
          It uses no AI and makes no estimates. The same data always gives the same
          report, and anything that could not be determined is shown as unknown.
        </p>
      </div>
      <div className="mt-10">
        {state.status === "loading" && <Loading title="Loading the scoring rules" />}
        {state.status === "error" && (
          <ErrorPanel error={state.error} onRetry={() => setAttempt((n) => n + 1)} />
        )}
        {state.status === "ready" && <Rules methodology={state.data} />}
      </div>
      <section className="mt-12 max-w-prose">
        <h2 className="text-2xl">Your privacy</h2>
        <p className="mt-2 text-muted">
          RepoLens never analyses private repositories and sets no cookies. The server
          keeps the latest report on each public repository for up to 30 days, to spare
          the GitHub API. It does not record who asked for it.
        </p>
      </section>
    </div>
  );
}

function Rules({ methodology }: { methodology: Methodology }) {
  return (
    <div className="space-y-12">
      <section>
        <h2 className="text-2xl">The rules</h2>
        <ul className="mt-3 max-w-prose list-disc space-y-1.5 pl-5">
          {methodology.scoring.map((rule) => (
            <li key={rule}>{rule}</li>
          ))}
        </ul>
      </section>
      {methodology.indicators.map((indicator) => (
        <section key={indicator.id}>
          <h2 className="text-2xl">{indicator.label}</h2>
          <p className="mt-1 text-muted">
            {indicator.summary} Counts for {indicator.weight}% of the overall score.
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[34rem] text-left">
              <thead>
                <tr className="border-b border-line-strong">
                  <th className="w-56 py-2 pr-4 font-medium">Check</th>
                  <th className="w-20 py-2 pr-6 text-right font-medium">Points</th>
                  <th className="py-2 font-medium">Rule</th>
                </tr>
              </thead>
              <tbody>
                {indicator.checks.map((check) => (
                  <tr key={check.label} className="border-b border-line align-top">
                    <td className="py-2 pr-4">{check.label}</td>
                    <td className="py-2 pr-6 text-right tabular-nums">
                      {check.max_points}
                    </td>
                    <td className="py-2 text-muted">{check.rule}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 font-medium">Limitations</p>
          <ul className="max-w-prose list-disc pl-5 text-muted">
            {indicator.limitations.map((limitation) => (
              <li key={limitation}>{limitation}</li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
