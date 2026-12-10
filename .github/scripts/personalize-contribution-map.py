from pathlib import Path
import re

ROUTE = "M 8 8 H 840 V 24 H 8 V 40 H 840 V 56 H 8 V 72 H 840 V 88 H 8 V 104 H 840"

PET_CSS = """
.pet-cat{fill:var(--pet-cat);stroke:var(--pet-cat-line);stroke-width:1.1;stroke-linejoin:round}
.pet-star{fill:var(--pet-star);stroke:var(--pet-star-line);stroke-width:0.9;stroke-linejoin:round}
.pet-eye{fill:var(--pet-eye)}
.pet-detail{fill:none;stroke:var(--pet-eye);stroke-width:0.8;stroke-linecap:round}
"""

PETS = f'''<g class="pet">
<animateMotion dur="84s" repeatCount="indefinite" rotate="0" path="{ROUTE}"/>
<g transform="translate(-8,-7)">
<path class="pet-cat" d="M1.5 5.5 1 1.2 5 3.1a7 7 0 0 1 6 0L15 1.2l-.5 4.3a6.6 6.6 0 1 1-13 0Z"/>
<circle class="pet-eye" cx="5.4" cy="7.2" r="0.7"/>
<circle class="pet-eye" cx="10.6" cy="7.2" r="0.7"/>
<path class="pet-detail" d="M7 9.2q1 1 2 0"/>
</g>
</g>
<g class="pet">
<animateMotion dur="84s" begin="-42s" repeatCount="indefinite" rotate="0" path="{ROUTE}"/>
<g transform="translate(-7,-7)">
<path class="pet-star" d="m7 0 1.8 4.8L14 7l-5.2 1.8L7 14 5.2 8.8 0 7l5.2-2.2Z"/>
<circle class="pet-eye" cx="5.4" cy="6.3" r="0.55"/>
<circle class="pet-eye" cx="8.6" cy="6.3" r="0.55"/>
<path class="pet-detail" d="M5.5 8.1q1.5 1.1 3 0"/>
</g>
</g>'''

THEME_COLORS = {
    "light": "--pet-cat:#9b85ff;--pet-cat-line:#5c46aa;--pet-star:#ffd166;--pet-star-line:#c38b16;--pet-eye:#241b36;",
    "dark": "--pet-cat:#c4b5fd;--pet-cat-line:#8b5cf6;--pet-star:#ffe08a;--pet-star-line:#d6a42b;--pet-eye:#211a31;",
}


def personalize(svg: str, dark: bool) -> str:
    style_match = re.search(r"<style>(.*?)</style>", svg, flags=re.DOTALL)
    if not style_match:
        raise ValueError("Generated SVG has no style block")

    css = style_match.group(1)
    css = re.sub(r"@keyframes [csu][a-zA-Z0-9_-]*\{(?:[^{}]|\{[^{}]*\})*\}", "", css)
    css = re.sub(r"\.(?:s|u)\.[a-zA-Z0-9_-]+\{[^{}]*\}", "", css)
    css = re.sub(r"\.(?:s|u)\{[^{}]*\}", "", css)
    def keep_dot_color(match: re.Match[str]) -> str:
        color = re.search(r"fill:[^;}]+", match.group(2))
        if color is None:
            raise ValueError("Generated contribution point has no static color")
        return f"{match.group(1)}{color.group(0)}}}"

    css = re.sub(r"(\.c\.c[a-zA-Z0-9_-]+\{)([^{}]*)(\})", keep_dot_color, css)
    css = re.sub(r"(\.c\{[^{}]*)animation:[^;}]+;?", r"\1", css)

    css += f":root{{{THEME_COLORS['dark' if dark else 'light']}}}{PET_CSS}"
    svg = svg[: style_match.start(1)] + css + svg[style_match.end(1) :]
    svg = re.sub(r'<rect class="[su] [su][a-zA-Z0-9_-]+"[^>]*/>', "", svg)
    svg = svg.replace("</svg>", PETS + "</svg>")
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
