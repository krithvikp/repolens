import type { ReactNode } from "react";
import type { ApiError } from "../api/client";

export function Loading({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div role="status" className="max-w-xl py-10">
      <p className="text-xl font-semibold">{title}</p>
      <div className="mt-4 h-1 overflow-hidden rounded bg-line" aria-hidden="true">
        <div className="progress h-full w-1/3 bg-accent" />
      </div>
      {children && <div className="mt-4 text-muted">{children}</div>}
    </div>
  );
}

const TITLES: Record<string, string> = {
  repository_not_found: "Repository not found",
  invalid_repository_url: "That address is not valid",
  github_rate_limited: "GitHub's request limit has been reached",
  too_many_requests: "Too many requests",
  repository_blocked: "Repository unavailable",
  network: "No connection to the server",
};

interface ErrorPanelProps {
  error: ApiError;
  onRetry: () => void;
  /** The heading level. Use h2 on a page that has its own title. */
  as?: "h1" | "h2";
}

export function ErrorPanel({ error, onRetry, as: Heading = "h1" }: ErrorPanelProps) {
  const retryTime =
    error.retryAt &&
    new Date(error.retryAt).toLocaleTimeString("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
    });
  return (
    <div role="alert" className="max-w-xl rounded-md border border-bad p-6">
      <Heading className="text-xl">
        {TITLES[error.code] ?? "The analysis did not finish"}
      </Heading>
      <p className="mt-2 text-muted">{error.message}</p>
      {retryTime && <p className="mt-2">The limit resets at {retryTime}.</p>}
      <button
        type="button"
        onClick={onRetry}
        className="mt-5 h-10 rounded bg-accent px-4 font-medium text-on-accent hover:bg-accent-strong"
      >
        Try again
      </button>
    </div>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return <div className="border-l-4 border-partial bg-panel px-4 py-3">{children}</div>;
}

/** Says that something is not known, in place of a chart or figure. */
export function Unavailable({ children }: { children: ReactNode }) {
  return (
    <p className="rounded border border-dashed border-line-strong p-4 text-muted">
      {children}
    </p>
  );
}

export function Limitations({ items }: { items: string[] }) {
  return (
    <section>
      <h2 className="text-lg">What this cannot tell you</h2>
      <ul className="mt-2 max-w-prose list-disc space-y-1 pl-5 text-muted">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}
