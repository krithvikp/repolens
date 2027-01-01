import { Layout } from "./components/Layout";
import { usePath } from "./lib/router";
import { AboutPage } from "./pages/AboutPage";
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

function Page({ path }: { path: string }) {
  const [first, owner, name, section = "", ...rest] = path.split("/").filter(Boolean);
  if (first === undefined) return <LandingPage />;
  if (first === "about" && owner === undefined) return <AboutPage />;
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
