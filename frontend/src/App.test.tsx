import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { App } from "./App";
import type { AnalysisResponse } from "./api/types";
import { report, response } from "./test/report";

const reply = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status });

/** Replaces the network. Returns the mock so tests can check what was requested. */
function stubFetch(answer: () => Promise<Response>) {
  const fetch = vi.fn((_url: string) => answer());
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

function open(path: string) {
  window.history.replaceState(null, "", path);
  render(<App />);
}

function openReport(section = "", changes: Partial<AnalysisResponse> = {}) {
  const fetch = stubFetch(async () => reply({ ...response, ...changes }));
  open(`/r/acme/widget${section}`);
  return fetch;
}

function search(text: string) {
  fireEvent.change(screen.getByLabelText("GitHub repository"), {
    target: { value: text },
  });
  fireEvent.click(screen.getByRole("button", { name: "Analyse" }));
}

describe("searching", () => {
  it("opens the report for a valid address", async () => {
    const fetch = stubFetch(async () => reply(response));
    open("/");
    search("https://github.com/acme/widget");
    await screen.findByText("Repository health");
    expect(window.location.pathname).toBe("/r/acme/widget");
    expect(fetch.mock.calls[0]?.[0]).toBe("/api/v1/repositories/acme/widget/analysis");
  });

  it("explains an invalid address without calling the server", () => {
    const fetch = stubFetch(async () => reply(response));
    open("/");
    search("not a repository");
    expect(screen.getByRole("alert").textContent).toContain("Enter a repository address");
    expect(fetch.mock.calls.length).toBe(0);
  });
});

describe("loading and errors", () => {
  it("shows what is happening while loading", () => {
    stubFetch(() => new Promise(() => undefined));
    open("/r/acme/widget");
    expect(screen.getByRole("status").textContent).toContain("Analysing acme/widget");
  });

  it("explains a missing repository", async () => {
    const error = { code: "repository_not_found", message: "It may be private." };
    stubFetch(async () => reply({ error }, 404));
    open("/r/acme/nothing");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Repository not found");
    expect(alert.textContent).toContain("It may be private.");
  });

  it("says when a rate limit resets", async () => {
    const error = {
      code: "github_rate_limited",
      message: "Limit reached.",
      retry_at: "2026-06-15T12:00:00Z",
    };
    stubFetch(async () => reply({ error }, 429));
    open("/r/acme/widget");
    expect((await screen.findByRole("alert")).textContent).toContain(
      "The limit resets at",
    );
  });

  it("recovers when trying again", async () => {
    let online = false;
    stubFetch(async () => {
      if (!online) throw new TypeError("Failed to fetch");
      return reply(response);
    });
    open("/r/acme/widget");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("could not be reached");
    online = true;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findByText("Repository health");
  });

  it("copes with a reply that is not JSON", async () => {
    stubFetch(async () => new Response("<html>Bad gateway</html>", { status: 502 }));
    open("/r/acme/widget");
    expect((await screen.findByRole("alert")).textContent).toContain("did not finish");
  });
});

describe("the report", () => {
  it("marks unknown facts instead of showing zero", async () => {
    openReport();
    const label = await screen.findByText("Open issues");
    expect(label.nextElementSibling?.textContent).toBe("Unknown");
    screen.getByText("None detected");
  });

  it("shows scores, and says when there is none", async () => {
    openReport();
    await screen.findByText("Repository health");
    expect(document.body.textContent).toContain("62 / 100 overall");
    // The unscored indicator itself, and the two checks without points.
    expect(screen.getAllByText("Not scored").length).toBe(3);
    screen.getByText("Does not apply to this repository");
    screen.getByRole("img", {
      name: "1 passed, 1 not met, 1 could not be determined",
    });
    screen.getByText("GitHub is still calculating these statistics.");
  });

  it("changes section without loading again", async () => {
    const fetch = openReport();
    fireEvent.click(await screen.findByRole("link", { name: "Documentation" }));
    screen.getByText("1 of 2 documentation items are in place.");
    expect(window.location.pathname).toBe("/r/acme/widget/documentation");
    expect(fetch.mock.calls.length).toBe(1);
  });

  it("asks for new data on request", async () => {
    const fetch = openReport("", { cached: true });
    fireEvent.click(await screen.findByRole("button", { name: "Analyse again" }));
    await screen.findByText(/analysed a few minutes ago/);
    expect(fetch.mock.calls[1]?.[0]).toContain("?refresh=true");
  });

  it("says when it is out of date", async () => {
    openReport("", { cached: true, stale_reason: "GitHub could not be reached." });
    await screen.findByText(/Showing an earlier report/);
  });

  it("warns about archived repositories", async () => {
    openReport("", {
      report: { ...report, repository: { ...report.repository, archived: true } },
    });
    await screen.findByText(/has archived this repository/);
  });
});

describe("report sections", () => {
  it("explains missing contributor statistics", async () => {
    openReport("/contributors");
    await screen.findByText("Who writes the code");
    screen.getByText("75%");
    screen.getByText("Everyone else");
    screen.getByText("GitHub is still calculating these statistics.");
  });

  it("marks incomplete issue counts", async () => {
    openReport("/maintenance");
    await screen.findByText("Unanswered issues: at least 12");
    screen.getByText("Long-standing issues: 0");
    screen.getByRole("link", { name: "#7 It breaks" });
  });

  it("filters recommendations", async () => {
    openReport("/recommendations");
    await screen.findByText("Publish a security policy");
    fireEvent.click(screen.getByRole("button", { name: "Low (1)" }));
    expect(screen.queryByText("Publish a security policy")).toBe(null);
    screen.getByText("Add a .gitignore file");
  });

  it("copies the recommendations", async () => {
    const writeText = vi.fn(async (_text: string) => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    openReport("/recommendations");
    fireEvent.click(await screen.findByRole("button", { name: "Copy as Markdown" }));
    await screen.findByText("Copied");
    expect(writeText.mock.calls[0]?.[0]).toContain("Publish a security policy");
  });
});

describe("history", () => {
  it("says which checks changed the score", async () => {
    openReport("/history");
    await screen.findByText("What changed");
    screen.getByText("up 7");
    screen.getByText("0 to 20 of 20 points");
    await screen.findByText("Overall score");
  });

  it("explains a first record", async () => {
    openReport("/history", { history: response.history.slice(0, 1) });
    await screen.findByText(/This is the first record/);
  });

  it("explains an empty history", async () => {
    openReport("/history", { history: [] });
    await screen.findByText(/There is no history yet/);
  });
});

describe("planning", () => {
  it("projects the score and copies only the plan", async () => {
    const writeText = vi.fn(async (_text: string) => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    openReport("/recommendations");
    fireEvent.click(
      await screen.findByRole("checkbox", { name: /Publish a security policy/ }),
    );
    screen.getByText("62 to 100");
    fireEvent.click(screen.getByRole("button", { name: "Copy plan as Markdown" }));
    await screen.findByText("Copied");
    expect(writeText.mock.calls[0]?.[0]).not.toContain(".gitignore");
    fireEvent.click(screen.getByRole("button", { name: "Clear plan" }));
    screen.getByText(/Tick the fixes/);
  });
});

describe("comparing", () => {
  function enter(first: string, second: string) {
    fireEvent.change(screen.getByLabelText("First repository"), {
      target: { value: first },
    });
    fireEvent.change(screen.getByLabelText("Second repository"), {
      target: { value: second },
    });
    fireEvent.click(screen.getByRole("button", { name: "Compare" }));
  }

  it("loads both repositories", async () => {
    const fetch = stubFetch(async () => reply(response));
    open("/compare/acme/widget");
    expect(fetch.mock.calls.length).toBe(0);
    enter("acme/widget", "https://github.com/acme/gadget");
    await screen.findByText("Scores side by side");
    expect(window.location.pathname).toBe("/compare/acme/widget/acme/gadget");
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      "/api/v1/repositories/acme/widget/analysis",
      "/api/v1/repositories/acme/gadget/analysis",
    ]);
  });

  it("refuses a repository compared with itself", () => {
    open("/compare");
    enter("acme/widget", "Acme/Widget");
    expect(screen.getByRole("alert").textContent).toContain("two different");
  });

  it("names the repository that could not be loaded", async () => {
    const error = { code: "repository_not_found", message: "It may be private." };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) =>
        url.includes("gone") ? reply({ error }, 404) : reply(response),
      ),
    );
    open("/compare/acme/widget/acme/gone");
    expect((await screen.findByRole("alert")).textContent).toContain("acme/gone:");
  });
});

describe("other pages", () => {
  it("shows the scoring rules from the server", async () => {
    stubFetch(async () =>
      reply({
        scoring: ["Unknown never counts as zero."],
        indicators: [
          {
            id: "licence",
            label: "Licence",
            weight: 10,
            summary: "Can others use it?",
            checks: [{ label: "Licence file", max_points: 60, rule: "A file exists." }],
            limitations: ["Not legal advice."],
          },
        ],
      }),
    );
    open("/about");
    await screen.findByText("Unknown never counts as zero.");
    screen.getByText("A file exists.");
  });

  for (const path of ["/nowhere", "/r/acme", "/r/acme/widget/nowhere", "/compare/acme"]) {
    it(`has a page for the unknown address ${path}`, () => {
      open(path);
      screen.getByText("Page not found");
    });
  }
});
