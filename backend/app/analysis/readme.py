"""Finding sections and examples in a README."""

import re
from functools import cached_property

# Anyone can write a README, so these patterns must take linear time on any input.
# Possessive quantifiers (*+ and ++) and narrow character classes prevent rescanning.
_FENCE = re.compile(r"^(?P<fence>```++|~~~++)[^\n]*\n(?P<body>.*?)(?:^(?P=fence)|\Z)", re.M | re.S)
_ATX = re.compile(r"^ {0,3}#{1,6}[ \t]+(?P<title>.+)$", re.M)
_UNDERLINED = re.compile(r"^(?P<title>\S[^\n]*)\n(?:={3,}|-{3,}|~{3,}|\^{3,})[ \t]*$", re.M)
_ASCIIDOC = re.compile(r"^={1,6}[ \t]+(?P<title>\S.*)$", re.M)
_HTML = re.compile(r"<h[1-6][^<>]*>(?P<title>(?:(?!</?h[1-6]).)*+)</h[1-6]>", re.I | re.S)
_MARKUP = re.compile(r"<[^<>]+>|!?\[([^\[\]]*)\]\((?:[^()]|\([^()]*\))*+\)|[*_`]")
_CODE_DIRECTIVE = re.compile(
    r"^\.\. (?:code-block|code|sourcecode)::|^----$|::\s*\n\s*\n {2,}\S", re.M
)

_INSTALL_HEADING = re.compile(
    r"\b(?:install(?:ation|ing)?|set[- ]?up|getting started|quick ?start"
    r"|build(?:ing)? from source)\b",
    re.I,
)
_USAGE_HEADING = re.compile(
    r"^\W*using\b|\b(?:usage|examples?|how to use|quick ?start|getting started|tutorial|demo"
    r"|basics?)\b",
    re.I,
)
_API_HEADING = re.compile(r"\b(?:api|reference|endpoints)\b", re.I)
_DOCS_HEADING = re.compile(r"\b(?:documentation|docs)\b", re.I)
_LICENCE_MENTION = re.compile(r"\blicen[cs]ed?\b", re.I)
_INSTALL_COMMAND = re.compile(
    r"\b(?:pip3? install|pipx install|uv (?:add|tool install|pip install)|poetry add"
    r"|conda install|npm (?:i|install|add)|npx |yarn add|pnpm (?:add|install)|bun add"
    r"|cargo (?:install|add)|go (?:install|get)|gem install|bundle add|composer require"
    r"|brew install|apt(?:-get)? install|dnf install|pacman -S|docker (?:pull|run)"
    r"|docker compose up|make install|dotnet add|git clone)\b",
    re.I,
)


class ReadmeText:
    def __init__(self, text: str) -> None:
        self._text = text.replace("\r\n", "\n")

    @cached_property
    def _prose(self) -> str:
        """The text without fenced code, where '#' would look like a heading."""
        return _FENCE.sub("\n", self._text)

    @cached_property
    def headings(self) -> list[str]:
        found = [
            # "## Title ##" is a valid heading, so drop the closing marks.
            (match.start(), match["title"].rstrip(" \t#"))
            for match in _ATX.finditer(self._prose)
        ]
        found += [
            (match.start(), match["title"])
            for pattern in (_UNDERLINED, _ASCIIDOC, _HTML)
            for match in pattern.finditer(self._prose)
        ]
        titles = (_MARKUP.sub(r"\1", title).strip() for _, title in sorted(found))
        return [title for title in titles if title]

    @cached_property
    def word_count(self) -> int:
        """Words of prose, ignoring code, markup and bare links."""
        prose = re.sub(r"https?://\S+", " ", _MARKUP.sub(r" \1 ", self._prose))
        return len(re.findall(r"[^\W\d_][\w'’-]*", prose))

    @property
    def installation_heading(self) -> str | None:
        return self._heading(_INSTALL_HEADING)

    @property
    def usage_heading(self) -> str | None:
        return self._heading(_USAGE_HEADING)

    @property
    def api_heading(self) -> str | None:
        return self._heading(_API_HEADING)

    @property
    def docs_heading(self) -> str | None:
        return self._heading(_DOCS_HEADING)

    @property
    def has_install_command(self) -> bool:
        return _INSTALL_COMMAND.search(self._text) is not None

    @property
    def has_code(self) -> bool:
        return bool(_FENCE.search(self._text) or _CODE_DIRECTIVE.search(self._text))

    @property
    def mentions_licence(self) -> bool:
        return _LICENCE_MENTION.search(self._text) is not None

    def _heading(self, pattern: re.Pattern[str]) -> str | None:
        # The first heading is normally the project's own name, such as "My API", so
        # it only counts when the whole heading matches.
        first, rest = self.headings[:1], self.headings[1:]
        if first and pattern.fullmatch(first[0]):
            return first[0]
        return next((h for h in rest if pattern.search(h)), None)
