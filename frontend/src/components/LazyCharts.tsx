import { lazy, Suspense, type ComponentProps, type ComponentType } from "react";
import type * as Charts from "./Charts";
import { Unavailable } from "./Feedback";

type Name = keyof typeof Charts;

/**
 * Charts need a large library, so it is only downloaded when one is shown. If that
 * fails, the rest of the page still works.
 */
function lazyChart<N extends Name>(name: N) {
  type Props = ComponentProps<(typeof Charts)[N]>;
  const Chart = lazy<ComponentType<object>>(() =>
    import("./Charts").then(
      (charts) => ({ default: charts[name] as ComponentType<object> }),
      () => ({ default: ChartFailed }),
    ),
  );
  return function LazyChart(props: Props) {
    return (
      <Suspense fallback={<div className="min-h-80 rounded-md border border-line" />}>
        <Chart {...props} />
      </Suspense>
    );
  };
}

function ChartFailed() {
  return <Unavailable>This chart could not be loaded. Reload the page.</Unavailable>;
}

export const TrendChart = lazyChart("TrendChart");
export const ActivityChart = lazyChart("ActivityChart");
export const ScoreChart = lazyChart("ScoreChart");
