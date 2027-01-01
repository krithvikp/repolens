import type { ActivitySeries, CheckStatus } from "../api/types";

const LOCALE = "en-GB";
const DAY = 86_400_000;

export const formatNumber = (value: number) => value.toLocaleString(LOCALE);

export const formatPercent = (share: number) =>
  share > 0 && share < 0.01 ? "<1%" : `${Math.round(share * 100)}%`;

/** Points to at most one decimal place. */
export const formatPoints = (value: number | null) =>
  value === null ? "none" : String(Math.round(value * 10) / 10);

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(LOCALE, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function formatAgo(iso: string, now: number = Date.now()): string {
  const days = Math.max(0, Math.floor((now - Date.parse(iso)) / DAY));
  if (days === 0) return "today";
  if (days < 60) return `${days} ${days === 1 ? "day" : "days"} ago`;
  if (days < 730) return `${Math.floor(days / 30)} months ago`;
  return `${Math.floor(days / 365)} years ago`;
}

/** Period starts are plain dates, so they are read and shown in UTC. */
export function formatPeriod(start: string, unit: ActivitySeries["unit"]): string {
  return new Date(start).toLocaleDateString(LOCALE, {
    timeZone: "UTC",
    ...(unit === "month"
      ? { month: "short", year: "2-digit" }
      : { day: "numeric", month: "short" }),
  });
}

export const STATUS_LABEL: Record<CheckStatus, string> = {
  pass: "Passed",
  partial: "Partly met",
  fail: "Not met",
  unknown: "Could not be determined",
  not_applicable: "Does not apply",
};
