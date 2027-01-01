import type { CheckStatus } from "../api/types";
import { SearchForm } from "../components/SearchForm";
import { CheckStrip, StripLegend } from "../components/Status";
import { usePageTitle } from "../hooks/usePageTitle";
import { Link } from "../lib/router";

const check = (
  label: string,
  max_points: number,
  status: CheckStatus,
  points: number | null,
) => ({
  id: label,
  label,
  max_points,
  status,
  points,
});

/** Invented results that teach the notation. They describe no real repository. */
const EXAMPLE = [
  {
    label: "Documentation",
    score: 78,
    checks: [
      check("README", 20, "pass", 20),
      check("README depth", 10, "partial", 5),
      check("Installation instructions", 15, "pass", 15),
      check("Usage examples", 15, "pass", 15),
      check("API documentation", 10, "fail", 0),
      check("Contribution guide", 15, "pass", 15),
      check("Code of conduct", 7, "fail", 0),
      check("Security policy", 8, "pass", 8),
    ],
  },
  {
    label: "Issue management",
    score: 71,
    checks: [
      check("Issues resolved", 40, "pass", 40),
      check("Issues answered", 30, "partial", 10),
      check("Long-standing issues", 30, "unknown", null),
    ],
  },
  {
    label: "Licence",
    score: 100,
    checks: [
      check("Licence file", 60, "pass", 60),
      check("Recognised licence", 25, "pass", 25),
      check("Licence in README", 15, "pass", 15),
    ],
  },
];

const INDICATORS = [
  ["Documentation", "Can a newcomer install, use and contribute to the project?"],
  ["Maintenance activity", "Are changes still being made, merged and released?"],
  ["Issue management", "Do reported problems get answered and resolved?"],
  ["Contributor activity", "How many people do the work, and how evenly is it shared?"],
  ["Licence", "Can others tell how they may use the code?"],
  [
    "Repository organisation",
    "Are there tests, CI and the files that make changes safe?",
  ],
  ["Community participation", "Are outsiders invited in, and do they take part?"],
] as const;

export function LandingPage() {
  const heading = usePageTitle("RepoLens");
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-x-14 gap-y-12 lg:grid-cols-[1.1fr_1fr]">
      <div className="lg:pt-6">
        <h1
          ref={heading}
          tabIndex={-1}
          className="text-4xl tracking-tight sm:text-5xl sm:leading-[1.1]"
        >
          Find out what your repository is missing
        </h1>
        <p className="mt-5 max-w-prose text-lg text-muted">
          RepoLens examines any public GitHub repository, shows the evidence behind every
          score and lists what to improve first.
        </p>
        <div className="mt-8 max-w-xl">
          <SearchForm large />
          <p className="mt-4">
            <Link href="/compare" className="link">
              Or compare two repositories
            </Link>
          </p>
        </div>
      </div>

      <section
        aria-labelledby="example-title"
        className="self-start rounded-md border border-line bg-panel p-5 sm:p-6"
      >
        <h2 id="example-title" className="text-lg">
          How to read a report
        </h2>
        <p className="mt-1 text-muted">
          Each segment is one check. Its width is what the check is worth, and its fill is
          what the repository earned. This example is made up.
        </p>
        <dl className="mt-5 space-y-4">
          {EXAMPLE.map(({ label, score, checks }) => (
            <div key={label} className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1.5">
              <dt className="font-medium">{label}</dt>
              <dd className="font-semibold tabular-nums">{score}</dd>
              <dd className="col-span-2">
                <CheckStrip checks={checks} />
              </dd>
            </div>
          ))}
        </dl>
        <div className="mt-5 border-t border-line pt-4">
          <StripLegend />
        </div>
      </section>

      <section aria-labelledby="indicators-title" className="lg:col-span-2">
        <h2 id="indicators-title" className="text-2xl">
          Seven indicators, scored separately
        </h2>
        <dl className="mt-4 grid border-t border-line sm:grid-cols-2 sm:gap-x-14">
          {INDICATORS.map(([label, question]) => (
            <div key={label} className="border-b border-line py-3">
              <dt className="font-medium">{label}</dt>
              <dd className="text-muted">{question}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-5 max-w-prose">
          Information that GitHub does not provide is marked as unknown and left out of
          the score.{" "}
          <Link href="/about" className="link">
            See how scoring works
          </Link>
        </p>
      </section>
    </div>
  );
}
