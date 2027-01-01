import { useEffect, useState } from "react";
import { ApiError } from "../api/client";

export type RequestState<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; error: ApiError };

/**
 * Runs `request` on mount and whenever its identity changes, so wrap it in
 * `useCallback`. An outdated request is cancelled and can never overwrite a newer one.
 */
export function useRequest<T>(
  request: (signal: AbortSignal) => Promise<T>,
): RequestState<T> {
  const [result, setResult] = useState<{ request: unknown; state: RequestState<T> }>();

  useEffect(() => {
    const controller = new AbortController();
    request(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) {
          setResult({ request, state: { status: "ready", data } });
        }
      },
      (reason: unknown) => {
        if (controller.signal.aborted) return;
        const error =
          reason instanceof ApiError
            ? reason
            : new ApiError("unknown", "Something went wrong. Try again.");
        setResult({ request, state: { status: "error", error } });
      },
    );
    return () => controller.abort();
  }, [request]);

  return result?.request === request ? result.state : { status: "loading" };
}
