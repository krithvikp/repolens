export interface RepositoryName {
  owner: string;
  name: string;
}

const OWNER = /^[a-z0-9][a-z0-9_-]{0,38}$/i;
const NAME = /^[a-z0-9._-]{1,100}$/i;

/**
 * Reads a GitHub URL, SSH address or `owner/name`. Returns null if it is none of these.
 * This is for quick feedback. The server validates again.
 */
export function parseRepository(input: string): RepositoryName | null {
  const text = input.trim();
  const path =
    /^(?:https?:\/\/)?(?:www\.)?github\.com\/([^?#]+)/i.exec(text)?.[1] ??
    /^git@github\.com:(.+)$/i.exec(text)?.[1] ??
    (/^[^/:]+\/[^/]+\/?$/.test(text) ? text : undefined);
  const [owner, rawName] = path?.split("/").filter(Boolean) ?? [];
  const name = rawName?.replace(/\.git$/i, "");
  if (
    !owner ||
    !name ||
    !OWNER.test(owner) ||
    !NAME.test(name) ||
    /^\.{1,2}$/.test(name)
  ) {
    return null;
  }
  return { owner, name };
}

export function comparisonPath(...repositories: RepositoryName[]): string {
  return ["/compare", ...repositories.map((r) => `${r.owner}/${r.name}`)].join("/");
}

export function repositoryPath({ owner, name }: RepositoryName, section = ""): string {
  return `/r/${owner}/${name}${section && `/${section}`}`;
}
