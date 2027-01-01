import { useEffect, useRef, type RefObject } from "react";

let firstPage = true;

/** Sets the document title. Attach the ref to the page's h1 to focus it on navigation. */
export function usePageTitle(title: string): RefObject<HTMLHeadingElement | null> {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    document.title = title === "RepoLens" ? title : `${title} | RepoLens`;
    // On the first page the browser's own focus is right.
    if (!firstPage) heading.current?.focus({ preventScroll: true });
    firstPage = false;
  }, [title]);
  return heading;
}
