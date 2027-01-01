import type { ReactNode } from "react";
import { Link, usePath } from "../lib/router";
import { SearchForm } from "./SearchForm";

const NAVIGATION = [
  { href: "/compare", label: "Compare" },
  { href: "/about", label: "How scoring works" },
];

export function Layout({ children }: { children: ReactNode }) {
  const path = usePath();
  return (
    <div className="flex min-h-screen flex-col">
      <a
        href="#content"
        className="sr-only rounded bg-accent text-on-accent focus:not-sr-only focus:absolute focus:z-20 focus:m-2 focus:px-3 focus:py-2"
      >
        Skip to content
      </a>
      <header className="border-b border-line">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <Link href="/" className="flex items-center gap-2 text-lg font-semibold">
            <img src="/favicon.svg" alt="" width="24" height="24" />
            RepoLens
          </Link>
          <nav aria-label="Main" className="flex gap-x-5">
            {NAVIGATION.map(({ href, label }) => (
              <Link
                key={href}
                href={href}
                aria-current={path === href ? "page" : undefined}
                className="py-2 text-muted hover:text-ink aria-[current]:font-medium aria-[current]:text-ink"
              >
                {label}
              </Link>
            ))}
          </nav>
          {path !== "/" && !path.startsWith("/compare") && (
            <div className="w-full sm:ml-auto sm:w-80">
              <SearchForm />
            </div>
          )}
        </div>
      </header>
      <main
        id="content"
        className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10"
      >
        {children}
      </main>
      <footer className="border-t border-line">
        <p className="mx-auto max-w-6xl px-4 py-5 text-sm text-muted sm:px-6">
          RepoLens reads public data from the GitHub API. It is open source under the MIT
          licence and is not affiliated with GitHub.
        </p>
      </footer>
    </div>
  );
}
