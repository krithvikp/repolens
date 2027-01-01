import type { AnalysisReport, CheckStatus, DocumentationItem } from "../api/types";
import { Limitations } from "../components/Feedback";
import { StatusIcon } from "../components/Status";

const GROUPS: { title: string; statuses: CheckStatus[] }[] = [
  { title: "Missing", statuses: ["fail"] },
  { title: "Could be better", statuses: ["partial"] },
  { title: "Could not be determined", statuses: ["unknown", "not_applicable"] },
  { title: "In place", statuses: ["pass"] },
];

export function DocumentationSection({ report }: { report: AnalysisReport }) {
  const items = report.documentation;
  const indicator = report.indicators.find((i) => i.id === "documentation");
  const inPlace = items.filter((item) => item.status === "pass").length;
  return (
    <div className="space-y-10">
      <p className="text-xl">
        {inPlace} of {items.length} documentation items are in place.
      </p>
      {GROUPS.map(({ title, statuses }) => {
        const group = items.filter((item) => statuses.includes(item.status));
        return (
          group.length > 0 && (
            <section key={title}>
              <h2 className="text-2xl">{title}</h2>
              <ul className="mt-3 border-t border-line">
                {group.map((item) => (
                  <Item key={item.id} item={item} />
                ))}
              </ul>
            </section>
          )
        );
      })}
      {indicator && <Limitations items={indicator.limitations} />}
    </div>
  );
}

function Item({ item }: { item: DocumentationItem }) {
  return (
    <li className="grid gap-x-10 gap-y-2 border-b border-line py-4 md:grid-cols-[1fr_1.4fr]">
      <div className="flex gap-3">
        <StatusIcon status={item.status} />
        <div className="min-w-0 [overflow-wrap:anywhere]">
          <h3>{item.label}</h3>
          <p className="mt-1 text-muted">{item.evidence}</p>
        </div>
      </div>
      {item.suggestion && (
        <div className="pl-8 md:pl-0">
          <p>{item.why_it_matters}</p>
          <p className="mt-2 text-muted">{item.suggestion}</p>
        </div>
      )}
    </li>
  );
}
