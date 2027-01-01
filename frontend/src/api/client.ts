import type { AnalysisResponse, Methodology } from "./types";

/** An error with a message that is ready to show. */
export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly retryAt: string | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { signal });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(
      "network",
      "The RepoLens server could not be reached. Check your connection and that the server is running.",
    );
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw toApiError(body);
  if (body === null) {
    throw new ApiError("bad_response", "The server sent a reply that could not be read.");
  }
  return body as T;
}

function toApiError(body: unknown): ApiError {
  const error = (
    body as { error?: { code?: string; message?: string; retry_at?: string } } | null
  )?.error;
  return new ApiError(
    error?.code ?? "unknown",
    error?.message ?? "The RepoLens server had a problem. Try again shortly.",
    error?.retry_at ?? null,
  );
}

export function fetchAnalysis(
  owner: string,
  name: string,
  refresh: boolean,
  signal: AbortSignal,
): Promise<AnalysisResponse> {
  const path = `/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(name)}/analysis`;
  return get(refresh ? `${path}?refresh=true` : path, signal);
}

export function fetchMethodology(signal: AbortSignal): Promise<Methodology> {
  return get("/methodology", signal);
}
