import { Layout } from "./components/Layout";
import { usePath } from "./lib/router";
import { AboutPage } from "./pages/AboutPage";
import { ComparePage } from "./pages/ComparePage";
import { LandingPage } from "./pages/LandingPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RepositoryPage, SECTIONS, type Section } from "./pages/RepositoryPage";

export function App() {
  return (
    <Layout>
      <Page path={usePath()} />
    </Layout>
  );
}

/** Reads /compare, /compare/a/b and /compare/a/b/c/d. Null for anything else. */
function comparison(parts: string[]) {
  if (![0, 2, 4].includes(parts.length)) return null;
  const at = (index: number) => {
    const [owner, name] = parts.slice(index, index + 2);
    return owner && name ? { owner, name } : undefined;
  };
  return { first: at(0), second: at(2) };
}

function Page({ path }: { path: string }) {
  const [first, owner, name, section = "", ...rest] = path.split("/").filter(Boolean);
  if (first === undefined) return <LandingPage />;
  if (first === "about" && owner === undefined) return <AboutPage />;
  if (first === "compare") {
    const pair = comparison(path.split("/").filter(Boolean).slice(1));
    if (pair) return <ComparePage key={path} {...pair} />;
  }
  if (first === "r" && owner && name && isSection(section) && rest.length === 0) {
    return (
      <RepositoryPage
        // A different repository starts from scratch.
        key={`${owner}/${name}`}
        owner={owner}
        name={name}
        section={section}
      />
    );
  }
  return <NotFoundPage />;
}

function isSection(value: string): value is Section {
  return Object.hasOwn(SECTIONS, value);
}
