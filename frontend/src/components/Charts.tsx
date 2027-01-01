import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ActivitySeries, TrendPoint } from "../api/types";
import { formatDate, formatNumber, formatPeriod } from "../lib/format";

interface Series {
  key: string;
  label: string;
  colour: string;
}

type Row = { start: string } & Record<string, string | number>;

interface ColumnChartProps {
  title: string;
  note?: ReactNode;
  unit: ActivitySeries["unit"];
  series: Series[];
  rows: Row[];
}

/** A column chart over time, with the same numbers available as a table. */
function ColumnChart({ title, note, unit, series, rows }: ColumnChartProps) {
  const period = (start: string) =>
    unit === "week" ? `Week of ${formatPeriod(start, unit)}` : formatPeriod(start, unit);
  return (
    <figure className="min-w-0 rounded-md border border-line p-4 sm:p-5">
      <figcaption>
        <h2 className="text-lg">{title}</h2>
        {note && <p className="mt-1 text-sm text-muted">{note}</p>}
      </figcaption>
      {series.length > 1 && (
        <ul className="mt-3 flex gap-5 text-sm">
          {series.map((s) => (
            <li key={s.key} className="flex items-center gap-2">
              <span className="size-3 rounded-[2px]" style={{ background: s.colour }} />
              {s.label}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-4 h-52" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={rows}
            barGap={2}
            barCategoryGap="20%"
            margin={{ top: 4, right: 0, bottom: 0, left: 0 }}
            accessibilityLayer={false}
          >
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis
              dataKey="start"
              tickFormatter={(start: string) => formatPeriod(start, unit)}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: "var(--line-strong)" }}
              minTickGap={24}
            />
            <YAxis
              width={40}
              allowDecimals={false}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              isAnimationActive={false}
              cursor={{ fill: "var(--panel)" }}
              content={({ active, payload, label }) =>
                active && payload?.length ? (
                  <div className="rounded border border-line-strong bg-page px-3 py-2 text-sm">
                    <p className="text-muted">{period(String(label))}</p>
                    {payload.map((entry, index) => (
                      <p key={series[index]?.key}>
                        <span className="font-semibold">{String(entry.value)}</span>{" "}
                        {series[index]?.label.toLowerCase()}
                      </p>
                    ))}
                  </div>
                ) : null
              }
            />
            {series.map((s) => (
              <Bar
                key={s.key}
                dataKey={s.key}
                name={s.label}
                fill={s.colour}
                radius={[3, 3, 0, 0]}
                maxBarSize={24}
                isAnimationActive={false}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-3 text-sm">
        <summary className="w-fit text-muted hover:text-ink">Show as a table</summary>
        <div className="mt-2 max-h-64 overflow-auto">
          <table className="w-full text-left tabular-nums">
            <thead>
              <tr className="border-b border-line">
                <th className="py-1 font-medium">Period</th>
                {series.map((s) => (
                  <th key={s.key} className="py-1 text-right font-medium">
                    {s.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.start} className="border-b border-line">
                  <td className="py-1">{period(row.start)}</td>
                  {series.map((s) => (
                    <td key={s.key} className="py-1 text-right">
                      {row[s.key]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

interface TrendChartProps {
  title: string;
  label: string;
  note?: string;
  unit: "week" | "month";
  points: TrendPoint[];
}

export function TrendChart({ title, label, note, unit, points }: TrendChartProps) {
  return (
    <ColumnChart
      title={title}
      note={note}
      unit={unit}
      series={[{ key: "value", label, colour: "var(--series-1)" }]}
      rows={points.map(({ start, value }) => ({ start, value }))}
    />
  );
}

interface ActivityChartProps {
  title: string;
  noun: string;
  activity: ActivitySeries;
}

export function ActivityChart({ title, noun, activity }: ActivityChartProps) {
  const scope = activity.complete
    ? `Covers all ${noun} opened in this time.`
    : `Based on ${formatNumber(activity.sample_size)} recent ${noun}. Older ones are not read.`;
  return (
    <ColumnChart
      title={title}
      note={`By opening date. “Resolved” counts those since closed or merged. ${scope}`}
      unit={activity.unit}
      series={[
        { key: "opened", label: "Opened", colour: "var(--series-1)" },
        { key: "closed", label: "Resolved", colour: "var(--series-2)" },
      ]}
      rows={activity.points.map(({ start, opened, closed }) => ({
        start,
        opened,
        closed,
      }))}
    />
  );
}

const DAY = 86_400_000;

/** The overall score over time. The list of changes below it gives the same numbers. */
export function ScoreChart({ points }: { points: { time: number; score: number }[] }) {
  const times = points.map((point) => point.time);
  const first = Math.min(...times);
  const last = Math.max(...times);
  const tick = (time: number) =>
    new Date(time).toLocaleString(
      "en-GB",
      last - first < 2 * DAY
        ? { hour: "2-digit", minute: "2-digit" }
        : { day: "numeric", month: "short" },
    );
  return (
    <figure className="min-w-0 rounded-md border border-line p-4 sm:p-5">
      <figcaption>
        <h2 className="text-lg">Overall score</h2>
        <p className="mt-1 text-sm text-muted">
          From {formatDate(new Date(first).toISOString())} to{" "}
          {formatDate(new Date(last).toISOString())}, out of 100.
        </p>
      </figcaption>
      <div className="mt-4 h-60" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={points}
            margin={{ top: 8, right: 12, bottom: 0, left: 0 }}
            accessibilityLayer={false}
          >
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis
              dataKey="time"
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              tickFormatter={tick}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: "var(--line-strong)" }}
              minTickGap={32}
              padding={{ left: 8, right: 8 }}
            />
            <YAxis
              width={40}
              domain={[0, 100]}
              ticks={[0, 25, 50, 75, 100]}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              isAnimationActive={false}
              cursor={{ stroke: "var(--line-strong)" }}
              content={({ active, payload, label }) =>
                active && payload?.length ? (
                  <div className="rounded border border-line-strong bg-page px-3 py-2 text-sm">
                    <p>
                      <span className="font-semibold">{String(payload[0]?.value)}</span> /
                      100
                    </p>
                    <p className="text-muted">
                      {new Date(Number(label)).toLocaleString("en-GB", {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })}
                    </p>
                  </div>
                ) : null
              }
            />
            <Line
              dataKey="score"
              type="linear"
              stroke="var(--series-1)"
              strokeWidth={2}
              dot={{
                r: 4,
                fill: "var(--series-1)",
                stroke: "var(--page)",
                strokeWidth: 2,
              }}
              activeDot={{ r: 5, stroke: "var(--page)", strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
