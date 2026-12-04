"""Small hand-drawn SVG icons and colour tones used on cards, tooltips and frame summaries.

Each icon is drawn on a 48 x 48 grid with round strokes. `svg(name, color)` returns inline SVG markup;
`data_uri(name, color)` returns it as an <img> source (used inside the map tooltip).
"""
import base64

TONES = {  # name -> (strong colour, soft background)
    "blue": ("#2F6FED", "#E8EFFE"),
    "violet": ("#7048E8", "#EFEAFE"),
    "orange": ("#F76707", "#FFF0E3"),
    "red": ("#E03131", "#FFECEC"),
    "green": ("#2B8A3E", "#E6F5E9"),
    "teal": ("#0C8599", "#E3F5F8"),
    "pink": ("#D6336C", "#FDEBF2"),
    "grey": ("#5C6670", "#EEF1F4"),
    "amber": ("#D9480F", "#FFF1E0"),
    "gold": ("#B7791F", "#FFF6DB"),
}

def _person(x, y, r=5, w=8):
    """Head at (x, y) with shoulders below it."""
    b = y + r + 12
    return f"<circle cx='{x}' cy='{y}' r='{r}'/><path d='M{x - w} {b} q0 -9 {w} -9 q{w} 0 {w} 9'/>"


SHAPES = {
    "bike": "<circle cx='12' cy='33' r='7'/><circle cx='36' cy='33' r='7'/><path d='M12 33 L20 21 H29 L36 33'/><path d='M26 21 L29 13 H35'/>",
    "rider": _person(24, 13, 6, 10),
    "two": _person(16, 14, 5, 8) + _person(32, 14, 5, 8),
    "three": _person(10, 17, 4.5, 6) + _person(24, 12, 4.5, 6) + _person(38, 17, 4.5, 6),
    "helmet": "<path d='M8 30 a16 16 0 0 1 32 0 v4 H8 z'/><path d='M24 14 v8'/><path d='M30 30 h10'/>",
    "nohelmet": "<path d='M8 30 a16 16 0 0 1 32 0 v4 H8 z'/><path d='M8 40 L40 8' stroke-width='3.5'/>",
    "peak": "<circle cx='22' cy='26' r='15'/><path d='M22 17 v9 l6 4'/><path d='M38 8 v10 M33 13 l5 -5 l5 5'/>",
    "quiet": "<circle cx='22' cy='26' r='15'/><path d='M22 17 v9 l6 4'/><path d='M38 8 v10 M33 13 l5 5 l5 -5'/>",
    "target": "<circle cx='24' cy='24' r='16'/><path d='M16 24 l6 6 l11 -12'/>",
    "camera": "<rect x='6' y='14' width='36' height='24' rx='5'/><circle cx='24' cy='26' r='7'/><path d='M17 14 l3 -5 h8 l3 5'/>",
    "head": "<circle cx='24' cy='20' r='9'/><path d='M12 40 q0 -10 12 -10 q12 0 12 10'/>",
    "globe": "<circle cx='24' cy='24' r='16'/><path d='M8 24 h32 M24 8 c-7 8 -7 24 0 32 M24 8 c7 8 7 24 0 32'/>",
    "chart": "<path d='M8 40 h32'/><path d='M13 40 v-12 M21 40 v-20 M29 40 v-8 M37 40 v-16'/>",
    "bulb": "<path d='M17 30 a11 11 0 1 1 14 0 v5 h-14 z'/><path d='M19 40 h10'/>",
    "rain": "<path d='M14 28 a9 9 0 0 1 2 -17 a11 11 0 0 1 20 4 a7 7 0 0 1 -2 13 z'/><path d='M17 34 l-2 6 M25 34 l-2 6 M33 34 l-2 6'/>",
}


def svg(name: str, color: str, size: int = 30) -> str:
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' viewBox='0 0 48 48' fill='none' stroke='{color}' "
            f"stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>{SHAPES[name]}</svg>")


def data_uri(name: str, color: str, size: int = 30) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg(name, color, size).encode()).decode()


def badge(name: str, tone: str, size: int = 46) -> str:
    """Icon in a soft round badge, centred."""
    strong, soft = TONES[tone]
    return (f"<div class='ibadge' style='background:{soft};width:{size}px;height:{size}px'>{svg(name, strong, int(size * 0.62))}</div>")
