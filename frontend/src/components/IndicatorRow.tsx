import type { Indicator } from "../api/types";
import { CheckStrip, StatusIcon } from "./Status";

function points(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(1);
}

/** One indicator. Opening it shows every check, its evidence and its points. */
export function IndicatorRow({ indicator }: { indicator: Indicator }) {
  const assessed = Math.round(indicator.coverage * 100);
  const scored = indicator.score !== null;
  return (
    <details className="group/open border-b border-line">
      <summary className="group grid list-none grid-cols-[1fr_auto_1.25rem] items-center gap-x-4 gap-y-2 py-4 sm:grid-cols-[13rem_1fr_6.5rem_1.25rem] [&::-webkit-details-marker]:hidden">
        <span className="font-medium group-hover:text-accent">{indicator.label}</span>
        <span className="order-last col-span-3 sm:order-none sm:col-span-1">
          <CheckStrip checks={indicator.checks} />
        </span>
        <span className="text-right">
          {scored ? (
            <>
              <span className="text-xl font-semibold tabular-nums">
                {indicator.score}
              </span>
              <span className="text-muted"> / 100</span>
            </>
          ) : (
            <span className="text-muted">Not scored</span>
          )}
        </span>
        <svg
          viewBox="0 0 16 16"
          className="size-4 text-muted group-open/open:rotate-180"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          aria-hidden="true"
        >
          <path d="m3.5 6 4.5 4.5L12.5 6" />
        </svg>
      </summary>
      <div className="pb-6 sm:pl-4">
        <ul className="divide-y divide-line">
          {indicator.checks.map((check) => (
            <li key={check.id} className="grid grid-cols-[1.25rem_1fr_auto] gap-x-3 py-3">
              <StatusIcon status={check.status} />
              <div>
                <p className="font-medium">{check.label}</p>
                <p className="text-muted">{check.detail}</p>
              </div>
              <p className="text-right text-sm text-muted tabular-nums">
                {check.points === null
                  ? "Not scored"
                  : `${points(check.points)} of ${points(check.max_points)}`}
              </p>
            </li>
          ))}
        </ul>
        {assessed > 0 && assessed < 100 && (
          <p className="mt-3">
            {scored
              ? `Scored from the ${assessed}% of points that could be assessed.`
              : `Only ${assessed}% of points could be assessed, which is too little for a score.`}
          </p>
        )}
        <div className="mt-3 max-w-prose text-sm text-muted">
          <p className="font-medium">Limitations</p>
          <ul className="list-disc pl-5">
            {indicator.limitations.map((limitation) => (
              <li key={limitation}>{limitation}</li>
            ))}
          </ul>
        </div>
      </div>
    </details>
  );
}
