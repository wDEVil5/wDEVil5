from pathlib import Path
import re

RETRO = {
    "light": ["#c94f86", "#c87535", "#287f75", "#5068aa", "#8255a1"],
    "dark": ["#ff6b8a", "#ffad66", "#f5df65", "#61dfbd", "#b49aff"],
}

SPRITES = '''
.snake-body-a{fill:var(--snake-a);stroke:var(--snake-a-line);stroke-width:.65}
.snake-body-b{fill:var(--snake-b);stroke:var(--snake-b-line);stroke-width:.65}
.snake-eye{fill:#17131f}
.goal-halo{fill:none;stroke:var(--goal);stroke-width:1.5}
.goal-star{fill:var(--goal)}
'''

SNAKE_CSS = {
    "light": "--snake-a:#ef6a8a;--snake-a-line:#9f3151;--snake-b:#43c6b3;--snake-b-line:#187c70;--goal:#e4a51b;",
    "dark": "--snake-a:#ff6685;--snake-a-line:#ffb0c0;--snake-b:#55e0ca;--snake-b-line:#b2fff0;--goal:#ffe36e;",
}


def point_cells(svg: str) -> list[tuple[str, float, float]]:
    cells = re.findall(
        r'<rect class="c (c[a-zA-Z0-9_-]+)" x="([\d.]+)" y="([\d.]+)"[^>]*/>',
        svg,
    )
    return [(name, float(x) + 6, float(y) + 6) for name, x, y in cells]


def winding_route(points: list[tuple[str, float, float]]) -> str:
    # Visit active days by week, alternating vertical direction like a winding trail.
    weeks: dict[float, list[tuple[str, float, float]]] = {}
    for point in points:
        weeks.setdefault(point[1], []).append(point)

    ordered: list[tuple[str, float, float]] = []
    for index, week in enumerate(sorted(weeks)):
        rows = sorted(weeks[week], key=lambda point: point[2], reverse=bool(index % 2))
        ordered.extend(rows)

    route: list[tuple[float, float]] = [(ordered[0][1], ordered[0][2])]
    for index, (_, x, y) in enumerate(ordered[1:], start=1):
        previous_x, previous_y = route[-1]
        if x != previous_x and y != previous_y:
            corner = (x, previous_y) if index % 2 else (previous_x, y)
            if corner != route[-1]:
                route.append(corner)
        route.append((x, y))

    return "M " + " L ".join(f"{x:g} {y:g}" for x, y in route)


def snake(name: str, path: str, duration: str, start: str = "0s") -> str:
    return f'''<g class="snake {name}">
<animateMotion dur="{duration}" begin="{start}" repeatCount="indefinite" rotate="auto" path="{path}"/>
<g>
<circle class="snake-body-{name}" cx="-15" cy="0" r="1.45"/>
<circle class="snake-body-{name}" cx="-11.5" cy="0" r="1.9"/>
<circle class="snake-body-{name}" cx="-7.8" cy="0" r="2.35"/>
<circle class="snake-body-{name}" cx="-4" cy="0" r="2.8"/>
<path class="snake-body-{name}" d="M-2.4-3.1 Q4-4.4 5.2 0 Q4 4.4-2.4 3.1 Q-4.2 0-2.4-3.1Z"/>
<circle class="snake-eye" cx="1.7" cy="-1.05" r=".48"/>
<circle class="snake-eye" cx="1.7" cy="1.05" r=".48"/>
</g>
</g>'''


def goal_marker(path: str) -> str:
    return f'''<g class="goal">
<animateMotion dur="101s" begin="-12s" repeatCount="indefinite" rotate="0" path="{path}"/>
<circle class="goal-halo" r="4">
<animate attributeName="r" values="3;8;3" dur="2.8s" repeatCount="indefinite"/>
<animate attributeName="opacity" values=".95;.08;.95" dur="2.8s" repeatCount="indefinite"/>
</circle>
<path class="goal-star" d="m0-2.6.75 1.85 1.85.75-1.85.75L0 2.6l-.75-1.85L-2.6 0l1.85-.75Z"/>
</g>'''


def personalize(svg: str, dark: bool) -> str:
    style_match = re.search(r"<style>(.*?)</style>", svg, flags=re.DOTALL)
    if not style_match:
        raise ValueError("Generated SVG has no style block")

    points = point_cells(svg)
    if not points:
        raise ValueError("Generated SVG has no highlighted contribution points")

    css = style_match.group(1)
    css = re.sub(r"@keyframes [csu][a-zA-Z0-9_-]*\{(?:[^{}]|\{[^{}]*\})*\}", "", css)
    css = re.sub(r"\.(?:s|u)\.[a-zA-Z0-9_-]+\{[^{}]*\}", "", css)
    css = re.sub(r"\.(?:s|u)\{[^{}]*\}", "", css)
    css = re.sub(r"\.c\.c[a-zA-Z0-9_-]+\{[^{}]*\}", "", css)
    css = re.sub(r"(\.c\{[^{}]*)animation:[^;}]+;?", r"\1", css)

    retro = RETRO["dark" if dark else "light"]
    for name, x, y in points:
        week = round((x - 8) / 16)
        row = round((y - 8) / 16)
        color = retro[(week + row * 2) % len(retro)]
        css += f".c.{name}{{fill:{color}}}"

    theme = "dark" if dark else "light"
    css += f":root{{{SNAKE_CSS[theme]}}}{SPRITES}"
    svg = svg[: style_match.start(1)] + css + svg[style_match.end(1) :]
    svg = re.sub(r'<rect class="[su] [su][a-zA-Z0-9_-]+"[^>]*/>', "", svg)
    svg = svg.replace("</svg>", "")

    winding = winding_route(points)
    sprites = (
        goal_marker(winding)
        + snake("a", winding, "118s")
        + snake("b", winding, "118s", "-59s")
    )
    svg += sprites + "</svg>"
    return svg


def main() -> None:
    files = list(Path("dist").glob("github-contribution-grid-snake*.svg"))
    if not files:
        raise SystemExit("No generated contribution SVGs found in dist/")

    for svg_path in files:
        original = svg_path.read_text()
        updated = personalize(original, dark=svg_path.stem.endswith("-dark"))
        if updated.count('class="c ') != original.count('class="c '):
            raise SystemExit(f"Contribution points changed unexpectedly in {svg_path}")
        if 'class="s s' in updated or 'class="u u' in updated:
            raise SystemExit(f"Original snake elements remain in {svg_path}")
        svg_path.write_text(updated)


if __name__ == "__main__":
    main()
