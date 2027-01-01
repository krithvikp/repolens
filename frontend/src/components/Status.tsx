import type { ReactNode } from "react";
import type { Check, CheckStatus } from "../api/types";
import { STATUS_LABEL } from "../lib/format";

const COLOUR: Record<CheckStatus, string> = {
  pass: "text-good",
  partial: "text-partial",
  fail: "text-bad",
  unknown: "text-muted",
  not_applicable: "text-muted",
};

const SHAPE: Record<CheckStatus, ReactNode> = {
  pass: <path d="m4.5 8.3 2.4 2.4 4.6-5" />,
  partial: <path d="M4.5 8h7" />,
  fail: <path d="m5.4 5.4 5.2 5.2m0-5.2-5.2 5.2" />,
  unknown: <path d="M6.2 6.4a1.9 1.9 0 1 1 2.6 1.8c-.5.2-.8.5-.8 1M8 11.3v.1" />,
  not_applicable: <path d="m5.5 10.5 5-5" />,
};

/** A status icon. Shape and text carry the meaning, so colour is never needed. */
export function StatusIcon({ status }: { status: CheckStatus }) {
  return (
    <svg
      viewBox="0 0 16 16"
      className={`size-5 shrink-0 ${COLOUR[status]}`}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      role="img"
      aria-label={STATUS_LABEL[status]}
    >
      <circle cx="8" cy="8" r="7" strokeWidth="1.2" />
      {SHAPE[status]}
    </svg>
  );
}

type StripCheck = Pick<Check, "id" | "label" | "status" | "points" | "max_points">;

function describe(checks: StripCheck[]): string {
  const order: CheckStatus[] = ["pass", "partial", "fail", "unknown"];
  return order
    .map((status) => ({
      status,
      count: checks.filter((c) => c.status === status).length,
    }))
    .filter(({ count }) => count > 0)
    .map(({ status, count }) => `${count} ${STATUS_LABEL[status].toLowerCase()}`)
    .join(", ");
}

/**
 * An indicator drawn as its checks. Each segment is as wide as the points it is worth
 * and filled as far as the points it earned, so the score can be read off the strip.
 */
export function CheckStrip({ checks }: { checks: StripCheck[] }) {
  const applicable = checks.filter((check) => check.status !== "not_applicable");
  if (applicable.length === 0) {
    return <p className="text-sm text-muted">Does not apply to this repository</p>;
  }
  return (
    <div
      className="flex h-4 w-full gap-[3px]"
      role="img"
      aria-label={describe(applicable)}
    >
      {applicable.map((check) => (
        <Segment key={check.id} check={check} />
      ))}
    </div>
  );
}

function Segment({ check }: { check: StripCheck }) {
  const { status, points, max_points } = check;
  const title = `${check.label}: ${STATUS_LABEL[status].toLowerCase()}`;
  const frame = {
    pass: "border-good",
    partial: "border-partial",
    fail: "border-bad",
    unknown: "hatched border-line-strong",
    not_applicable: "",
  }[status];
  return (
    <div
      title={title}
      className={`min-w-1 overflow-hidden rounded-[2px] border ${frame}`}
      style={{ flexGrow: max_points, flexBasis: 0 }}
    >
      {points !== null && points > 0 && (
        <div
          className={`h-full ${status === "pass" ? "bg-good" : "bg-partial"}`}
          style={{ width: `${(100 * points) / max_points}%` }}
        />
      )}
    </div>
  );
}

const LEGEND: StripCheck[] = [
  { id: "a", label: "Passed", status: "pass", points: 1, max_points: 1 },
  { id: "b", label: "Partly met", status: "partial", points: 0.5, max_points: 1 },
  { id: "c", label: "Not met", status: "fail", points: 0, max_points: 1 },
  {
    id: "d",
    label: "Could not be determined",
    status: "unknown",
    points: null,
    max_points: 1,
  },
];

export function StripLegend() {
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-muted">
      {LEGEND.map((entry) => (
        <li key={entry.id} className="flex items-center gap-2">
          <span className="flex h-3.5 w-7" aria-hidden="true">
            <Segment check={entry} />
          </span>
          {entry.label}
        </li>
      ))}
    </ul>
  );
}
