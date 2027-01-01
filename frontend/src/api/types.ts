/** Mirrors `backend/app/schemas.py`. Change both together. Dates are ISO strings. */

export type CheckStatus = "pass" | "partial" | "fail" | "unknown" | "not_applicable";
export type Priority = "high" | "medium" | "low";

export interface RepositorySummary {
  owner: string;
  name: string;
  url: string;
  description: string | null;
  homepage: string | null;
  language: string | null;
  topics: string[];
  created_at: string;
  updated_at: string;
  pushed_at: string | null;
  licence: { name: string; spdx_id: string | null } | null;
  stars: number;
  forks: number;
  open_issues: number | null;
  open_pull_requests: number | null;
  contributors: number | null;
  default_branch: string;
  archived: boolean;
  is_fork: boolean;
}

export interface Check {
  id: string;
  label: string;
  status: CheckStatus;
  points: number | null;
  max_points: number;
  detail: string;
}

export interface Indicator {
  id: string;
  label: string;
  score: number | null;
  coverage: number;
  weight: number;
  checks: Check[];
  limitations: string[];
}

export interface DocumentationItem {
  id: string;
  label: string;
  status: CheckStatus;
  evidence: string;
  why_it_matters: string;
  suggestion: string | null;
}

export interface TrendPoint {
  start: string;
  value: number;
}

export interface ActivitySeries {
  unit: "day" | "week" | "month";
  sample_size: number;
  complete: boolean;
  points: { start: string; opened: number; closed: number }[];
}

export interface ContributorAnalytics {
  top_contributors: {
    login: string;
    url: string | null;
    contributions: number;
    share: number;
  }[];
  other_contributions: number;
  distribution_note: string;
  weekly_commits: TrendPoint[] | null;
  active_contributors: TrendPoint[] | null;
  recent_authors: number | null;
  recent_authors_is_minimum: boolean;
  pull_requests: ActivitySeries | null;
  issues: ActivitySeries | null;
}

export interface IssueFinding {
  count: number | null;
  is_minimum: boolean;
  examples: {
    number: number;
    title: string;
    url: string;
    created_at: string;
    updated_at: string;
    comments: number;
  }[];
  explanation: string;
}

export interface MaintenanceReport {
  last_commit_at: string | null;
  latest_release_tag: string | null;
  latest_release_at: string | null;
  long_standing: IssueFinding;
  unanswered: IssueFinding;
  median_days_to_close: number | null;
  closed_sample_size: number;
  reviews: {
    window_days: number;
    comments: number;
    is_minimum: boolean;
    pull_requests: number;
    reviewers: number;
  } | null;
  observations: string[];
  limitations: string[];
}

export interface Recommendation {
  id: string;
  indicator: string;
  title: string;
  priority: Priority;
  missing: string;
  why_it_matters: string;
  steps: string[];
  learn_more_url: string | null;
}

export interface AnalysisReport {
  report_version: number;
  generated_at: string;
  repository: RepositorySummary;
  overall: { score: number | null; scored_indicators: number; total_indicators: number };
  indicators: Indicator[];
  documentation: DocumentationItem[];
  contributors: ContributorAnalytics;
  maintenance: MaintenanceReport;
  recommendations: Recommendation[];
  data_gaps: { section: string; reason: string; temporary: boolean }[];
  rate_limit: { remaining: number; limit: number; reset_at: string } | null;
}

/** Points are null when a check was not scored. */
export interface CheckChange {
  id: string;
  label: string;
  indicator: string;
  before: number | null;
  after: number | null;
  max_points: number;
  detail: string;
}

export interface AnalysisResponse {
  report: AnalysisReport;
  /** Oldest first. */
  history: { generated_at: string; score: number | null; changes: CheckChange[] }[];
  cached: boolean;
  stale_reason: string | null;
}

export interface Methodology {
  scoring: string[];
  indicators: {
    id: string;
    label: string;
    weight: number;
    summary: string;
    checks: { label: string; max_points: number; rule: string }[];
    limitations: string[];
  }[];
}
