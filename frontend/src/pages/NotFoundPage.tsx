import { usePageTitle } from "../hooks/usePageTitle";
import { Link } from "../lib/router";

export function NotFoundPage() {
  const heading = usePageTitle("Page not found");
  return (
    <div>
      <h1 ref={heading} tabIndex={-1} className="text-3xl">
        Page not found
      </h1>
      <p className="mt-3 text-muted">
        Search for a repository above, or{" "}
        <Link href="/" className="link">
          go to the start page
        </Link>
        .
      </p>
    </div>
  );
}
