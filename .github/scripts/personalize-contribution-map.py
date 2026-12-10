from pathlib import Path
import re

RETRO = {
    "light": ["#c94f86", "#c87535", "#287f75", "#5068aa", "#8255a1"],
    "dark": ["#ff6b8a", "#ffad66", "#f5df65", "#61dfbd", "#b49aff"],
}


def personalize(svg: str, dark: bool) -> str:
    style_match = re.search(r"<style>(.*?)</style>", svg, flags=re.DOTALL)
    if not style_match:
        raise ValueError("Generated SVG has no style block")

    cells = {
        name: (float(x) + 6, float(y) + 6)
        for name, x, y in re.findall(
            r'<rect class="c (c[a-zA-Z0-9_-]+)" x="([\d.]+)" y="([\d.]+)"[^>]*/>',
            svg,
        )
    }
    if not cells:
        raise ValueError("Generated SVG has no highlighted contribution points")

    palette = RETRO["dark" if dark else "light"]
    css = style_match.group(1)

    def color_dot(match: re.Match[str]) -> str:
        name = match.group(2)
        declarations = match.group(3)
        if name not in cells:
            return match.group(0)
        x, y = cells[name]
        week = round((x - 8) / 16)
        row = round((y - 8) / 16)
        color = palette[(week + row * 2) % len(palette)]
        declarations, count = re.subn(r"fill:[^;}]+", f"fill:{color}", declarations, count=1)
        if not count:
            raise ValueError(f"Contribution point {name} has no fill declaration")
        return f"{match.group(1)}{name}{{{declarations}}}"

    css = re.sub(r"(\.c\.)(c[a-zA-Z0-9_-]+)\{([^{}]*)\}", color_dot, css)
    css, slowed = re.subn(
        r"(animation:none(?: linear)? )([\d.]+)ms( linear)? infinite",
        "animation:none 41860ms linear infinite",
        css,
    )
    if not slowed:
        raise ValueError("Could not find the generated snake animation duration")

    return svg[: style_match.start(1)] + css + svg[style_match.end(1) :]


def main() -> None:
    files = list(Path("dist").glob("github-contribution-grid-snake*.svg"))
    if not files:
        raise SystemExit("No generated contribution SVGs found in dist/")

    for svg_path in files:
        original = svg_path.read_text()
        updated = personalize(original, dark=svg_path.stem.endswith("-dark"))
        if updated.count('class="c ') != original.count('class="c '):
            raise SystemExit(f"Contribution points changed unexpectedly in {svg_path}")
        if updated.count("@keyframes c") != original.count("@keyframes c"):
            raise SystemExit(f"Snake consumption animation changed unexpectedly in {svg_path}")
        if 'class="s s' not in updated:
            raise SystemExit(f"Generated snake is missing in {svg_path}")
        svg_path.write_text(updated)


if __name__ == "__main__":
    main()
