"""Writes docs/METHODOLOGY.md. Run with ``python -m scripts.write_methodology``."""

from pathlib import Path

from app.analysis.methodology import describe

TARGET = Path(__file__).resolve().parents[2] / "docs" / "METHODOLOGY.md"


def render() -> str:
    method = describe()
    lines = [
        "# Scoring methodology",
        "",
        "<!-- Generated from backend/app/analysis/methodology.py. Do not edit by hand. -->",
        "",
        "## Rules",
        "",
        *(f"- {rule}" for rule in method.scoring),
    ]
    for indicator in method.indicators:
        lines += [
            "",
            f"## {indicator.label}",
            "",
            f"{indicator.summary} Counts for {indicator.weight}% of the overall score.",
            "",
            "| Check | Points | Rule |",
            "| --- | ---: | --- |",
            *(f"| {c.label} | {c.max_points:g} | {c.rule} |" for c in indicator.checks),
            "",
            "Limitations:",
            "",
            *(f"- {limitation}" for limitation in indicator.limitations),
        ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    TARGET.write_text(render(), encoding="utf-8")
