"""Petit moteur de rendu SVG pour des vues ArchiMate 3.2 (éléments, icônes, relations)."""
import re
from html import escape
from pathlib import Path

INK = "#1b2624"
FILL = {"motivation": "#ddd6f3", "business": "#fff6b0", "application": "#bdeaf2", "technology": "#cbe8bd", "migration": "#ffe0de"}
LAYER = {
    "driver": "motivation", "goal": "motivation", "principle": "motivation", "requirement": "motivation",
    "actor": "business", "role": "business", "business-process": "business", "business-object": "business",
    "component": "application", "application-service": "application", "application-function": "application", "data-object": "application",
    "node": "technology", "system-software": "technology", "artifact": "technology", "network": "technology", "technology-service": "technology",
    "work-package": "migration", "plateau": "migration", "gap": "migration",
}


def icon(kind, x, y):
    """Icône normalisée, dans un carré de 16 px dont (x, y) est le coin haut gauche."""
    shapes = {
        "driver": '<circle cx="8" cy="8" r="6"/><path d="M8 0v16M0 8h16M2.5 2.5l11 11M13.5 2.5l-11 11"/>',
        "goal": f'<circle cx="8" cy="8" r="7"/><circle cx="8" cy="8" r="4.3"/><circle cx="8" cy="8" r="1.6" fill="{INK}"/>',
        "principle": f'<path d="M2.5 1.5q5.5-1.5 11 0q1.5 6.500 0 13q-5.500 1.500-11 0q-1.500-6.500 0-13z"/><path d="M8 4v5.500M8 11v1.800" stroke-width="1.800"/>',
        "requirement": '<path d="M4 3.500h12l-4 9H0z"/>',
        "actor": '<circle cx="8" cy="3.500" r="2.800"/><path d="M8 6.300v5M3 8.300h10M8 11.300l-4 4.500M8 11.300l4 4.500"/>',
        "role": '<path d="M3.500 4h9M3.500 12h9"/><ellipse cx="12.500" cy="8" rx="2.500" ry="4"/><path d="M3.500 4a2.500 4 0 0 0 0 8"/>',
        "business-process": '<path d="M0 5.500h9V2.500l7 5.500l-7 5.500v-3H0z"/>',
        "business-object": '<path d="M0 2.500h16v11H0zM0 6h16"/>',
        "data-object": '<path d="M0 2.500h16v11H0zM0 6h16"/>',
        "component": f'<path d="M4 1h12v14H4z"/><path d="M0.500 3.500h7v3h-7zM0.500 9h7v3h-7z" fill="{FILL["application"]}"/>',
        "application-service": '<rect x="0" y="3.500" width="16" height="9" rx="4.500"/>',
        "technology-service": '<rect x="0" y="3.500" width="16" height="9" rx="4.500"/>',
        "application-function": '<path d="M1 5l7-4l7 4v10l-7-4l-7 4z"/>',
        "node": '<path d="M0.500 4.500h11v11h-11zM0.500 4.500l4-4h11l-4 4M15.500 0.500v11l-4 4"/>',
        "system-software": f'<circle cx="10" cy="6" r="5.500"/><circle cx="6.500" cy="9.500" r="5.500" fill="{FILL["technology"]}"/>',
        "artifact": '<path d="M2 0.500h8l4 4v11H2zM10 0.500v4h4"/>',
        "network": f'<path d="M4 3.500h10l-3 9H1z"/><g fill="{INK}"><circle cx="4" cy="3.500" r="1.800"/><circle cx="14" cy="3.500" r="1.800"/><circle cx="11" cy="12.500" r="1.800"/><circle cx="1.800" cy="12.500" r="1.800"/></g>',
        "work-package": '<path d="M12 12.500H6.500a5.500 5.500 0 1 1 5.500-5.500v5.500M9 9.500l3 3l-3 3"/>',
        "plateau": '<path d="M5 3h11M2.500 8h11M0 13h11" stroke-width="2.200"/>',
        "gap": '<circle cx="8" cy="8" r="6"/><path d="M0 6h16M0 10h16"/>',
    }
    return f'<g transform="translate({x} {y})" fill="none" stroke="{INK}" stroke-width="1.1">{shapes[kind]}</g>'


# relation : (début de ligne, fin de ligne, pointillés)
RELATIONS = {
    "serving": (None, "open", None),
    "realization": (None, "hollow", "5 3"),
    "assignment": ("ball", "solid", None),
    "access": (None, "open", "2 3"),
    "flow": (None, "solid", "7 4"),
    "triggering": (None, "solid", None),
    "composition": ("diamond", None, None),
    "influence": (None, "open", "7 4"),
    "association": (None, None, None),
}
LEGEND = {
    "serving": "Service", "realization": "Réalisation", "assignment": "Affectation", "access": "Accès", "flow": "Flux",
    "triggering": "Déclenchement", "composition": "Composition", "influence": "Influence", "association": "Association",
}
MARKERS = f"""<defs>
<marker id="open" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1l9 5l-9 5" fill="none" stroke="{INK}" stroke-width="1.3"/></marker>
<marker id="solid" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1.500l9 4.500l-9 4.500z" fill="{INK}"/></marker>
<marker id="hollow" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="16" refX="13" refY="8" orient="auto"><path d="M1 2l12 6l-12 6z" fill="#fff" stroke="{INK}" stroke-width="1.2"/></marker>
<marker id="ball" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" refX="4" refY="5" orient="auto"><circle cx="5" cy="5" r="3.500" fill="{INK}"/></marker>
<marker id="diamond" markerUnits="userSpaceOnUse" markerWidth="18" markerHeight="12" refX="1" refY="6" orient="auto"><path d="M1 6l7.500-4.500l7.500 4.500l-7.500 4.500z" fill="{INK}"/></marker>
</defs>"""


LOGOS = Path(__file__).parent.parent / "docs" / "logos"


def logo(slug, x, y, size=22):
    """Logo du produit, en complément du symbole ArchiMate qui donne le type de l'élément."""
    path = re.search(r"<path .*?/>", (LOGOS / f"{slug}.svg").read_text(encoding="utf-8")).group()
    return f'<g transform="translate({x:g} {y:g}) scale({size / 24:g})">{path}</g>'


def wrap(text, width, size=14):
    lines, line = [], ""
    text = re.sub(r" (?=[?!:;»])|(?<=«) |(?<=\d) (?=h\b)", "\u00a0", text)  # espaces insécables
    for word in text.split(" "):
        candidate = f"{line} {word}".strip()
        if line and len(candidate) * size * 0.53 > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line]


class View:
    def __init__(self, width, height, title):
        self.w, self.h, self.title = width, height, title
        self.boxes, self.under, self.over, self.used = {}, [], [], []

    def add(self, key, kind, name, x, y, w=170, h=64, group=False, logos=(), note=()):
        """Élément ; logos : produits qui le réalisent ; note : lignes d'emplacement ou de format ; group=True place le nom en haut pour qu'il puisse en contenir d'autres."""
        self.boxes[key] = (x, y, w, h)
        layer = LAYER[kind]
        rounded = kind in ("business-process", "application-service", "application-function", "technology-service", "work-package")
        if layer == "motivation":
            c = 9
            shape = f'<path d="M{x+c} {y}h{w-2*c}l{c} {c}v{h-2*c}l{-c} {c}h{-(w-2*c)}l{-c} {-c}v{-(h-2*c)}z"'
        else:
            shape = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{10 if rounded else 0}"'
        opacity = ' fill-opacity=".45"' if group else ""
        out = [f'{shape} fill="{FILL[layer]}"{opacity} stroke="{INK}"/>', icon(kind, x + w - 23, y + 7)]
        shift = 28 * len(logos)
        lines = wrap(name, w - shift - (60 if group else 34))
        out += [logo(slug, x + 10 + 28 * i, y + 5 if group else y + h / 2 - 11) for i, slug in enumerate(logos)]
        top = y + 20 if group else y + h / 2 - (len(lines) - 1) * 9 + 5 - len(note) * 7.5
        for i, line in enumerate(lines):
            cx = x + 12 + shift if group else x + (w - 14 + shift) / 2
            anchor = "start" if group else "middle"
            out.append(f'<text x="{cx}" y="{top + i * 18}" text-anchor="{anchor}"{" font-weight=\"600\"" if group else ""}>{escape(line)}</text>')
        for i, line in enumerate(note):
            out.append(f'<text x="{x + (w - 14 + shift) / 2:g}" y="{top + len(lines) * 18 + i * 15 - 1:g}" text-anchor="middle" font-size="11.5" font-family="Consolas, Menlo, \'Liberation Mono\', monospace">{escape(line)}</text>')
        self.under.append("\n".join(out))

    def port(self, key, side, shift=0):
        x, y, w, h = self.boxes[key]
        return {"l": (x, y + h / 2 + shift), "r": (x + w, y + h / 2 + shift), "t": (x + w / 2 + shift, y), "b": (x + w / 2 + shift, y + h)}[side]

    def rel(self, kind, a, b, label=None, via=(), at=None):
        """a et b : « clé:côté[:décalage] » ; via : points intermédiaires ; at : position du libellé."""
        def parse(ref):
            key, side, *shift = ref.split(":")
            return self.port(key, side, float(shift[0]) if shift else 0)
        points = [parse(a), *via, parse(b)]
        start, end, dash = RELATIONS[kind]
        attrs = (f' marker-start="url(#{start})"' if start else "") + (f' marker-end="url(#{end})"' if end else "") + (f' stroke-dasharray="{dash}"' if dash else "")
        self.over.append(f'<polyline points="{" ".join(f"{px:g},{py:g}" for px, py in points)}" fill="none" stroke="{INK}" stroke-width="1.3"{attrs}/>')
        if kind not in self.used:
            self.used.append(kind)
        if label:
            if at is None:
                (x1, y1), (x2, y2) = points[len(points) // 2 - 1], points[len(points) // 2]
                at = ((x1 + x2) / 2, (y1 + y2) / 2)
            lines = label.split("\n")
            width = max(map(len, lines)) * 6.7 + 8
            height = 16 * len(lines)
            self.over.append(f'<rect x="{at[0]-width/2:g}" y="{at[1]-height/2:g}" width="{width:g}" height="{height}" fill="#fff"/>')
            for i, line in enumerate(lines):
                self.over.append(f'<text x="{at[0]:g}" y="{at[1]-height/2+12+i*16:g}" text-anchor="middle" font-size="12.5">{escape(line)}</text>')

    def svg(self):
        legend, x, y = [], 12, self.h + 24
        for kind in self.used:
            start, end, dash = RELATIONS[kind]
            attrs = (f' marker-start="url(#{start})"' if start else "") + (f' marker-end="url(#{end})"' if end else "") + (f' stroke-dasharray="{dash}"' if dash else "")
            legend.append(f'<line x1="{x}" y1="{y}" x2="{x+44}" y2="{y}" stroke="{INK}" stroke-width="1.3"{attrs}/><text x="{x+52}" y="{y+4}" font-size="12.5">{LEGEND[kind]}</text>')
            x += 70 + len(LEGEND[kind]) * 7.5
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h + 44}" role="img" aria-label="{escape(self.title, quote=True)}" '
                f'font-family="\'Segoe UI\', Roboto, \'Helvetica Neue\', Arial, sans-serif" font-size="14" fill="{INK}">\n<title>{escape(self.title)}</title>\n{MARKERS}\n'
                f'<rect width="{self.w}" height="{self.h + 44}" fill="#fff"/>\n' + "\n".join(self.under + self.over)
                + f'\n<line x1="0" x2="{self.w}" y1="{self.h+4}" y2="{self.h+4}" stroke="#d5dcd9"/>\n' + "\n".join(legend) + "\n</svg>\n")
