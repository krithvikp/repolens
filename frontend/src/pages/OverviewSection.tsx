import type { AnalysisReport } from "../api/types";
import { IndicatorRow } from "../components/IndicatorRow";
import { StripLegend } from "../components/Status";
import { repositoryPath } from "../lib/repository";
import { Link } from "../lib/router";

const SHOWN = 3;

export function OverviewSection({ report }: { report: AnalysisReport }) {
  const { overall, indicators, recommendations, data_gaps, repository } = report;
  return (
    <div className="space-y-12">
      <section aria-labelledby="health-title">
        <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
          <div>
            <h2 id="health-title" className="text-2xl">
              Repository health
            </h2>
            <p className="mt-1 max-w-prose text-muted">
              {overall.score === null
                ? "Too little information was available for an overall score."
                : `The weighted mean of ${overall.scored_indicators} of ${overall.total_indicators} indicators. Use it as a starting point, not a verdict.`}{" "}
              <Link href="/about" className="link">
                How scoring works
              </Link>
            </p>
          </div>
          {overall.score !== null && (
            <p>
              <span className="text-5xl font-semibold tabular-nums">{overall.score}</span>
              <span className="text-lg text-muted"> / 100 overall</span>
            </p>
          )}
        </div>
        <div className="mt-6 border-t border-line">
          {indicators.map((indicator) => (
            <IndicatorRow key={indicator.id} indicator={indicator} />
          ))}
        </div>
        <div className="mt-4">
          <StripLegend />
        </div>
      </section>

      <section aria-labelledby="next-title">
        <h2 id="next-title" className="text-2xl">
          What to improve first
        </h2>
        {recommendations.length === 0 ? (
          <p className="mt-2 text-muted">
            Every check that could be assessed passed. There is nothing to recommend.
          </p>
        ) : (
          <>
            <ul className="mt-4 grid gap-4 md:grid-cols-3">
              {recommendations.slice(0, SHOWN).map((item) => (
                <li key={item.id} className="rounded-md border border-line p-5">
                  <h3 className="text-lg">{item.title}</h3>
                  <p className="mt-2 text-muted">{item.why_it_matters}</p>
                </li>
              ))}
            </ul>
            <p className="mt-4">
              <Link href={repositoryPath(repository, "recommendations")} className="link">
                {recommendations.length > SHOWN
                  ? `See all ${recommendations.length} recommendations`
                  : "See how to do this"}
              </Link>
            </p>
          </>
        )}
      </section>

      {data_gaps.length > 0 && (
        <section aria-labelledby="gaps-title">
          <h2 id="gaps-title" className="text-2xl">
            What could not be determined
          </h2>
          <dl className="mt-4 border-t border-line">
            {data_gaps.map((gap) => (
              <div
                key={gap.section + gap.reason}
                className="grid gap-x-6 border-b border-line py-3 sm:grid-cols-[16rem_1fr]"
              >
                <dt className="font-medium">{gap.section}</dt>
                <dd className="text-muted">{gap.reason}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}
