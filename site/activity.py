"""Diagrammes d'activité UML à couloirs, un couloir par acteur. Chaque étape occupe une ligne, de haut en bas."""
from html import escape

from archimate import INK, MARKERS, logo, wrap

RED = "#b3261e"
HEAD, TOP, GAP, MARGIN = 48, 34, 40, 26


class Activity:
    def __init__(self, title, *lanes, width=980):
        """lanes : (clé, nom, logo ou None)"""
        self.title, self.lanes, self.steps, self.jumps = title, lanes, [], []
        self.lane_w = (width - MARGIN) / len(lanes)
        self.w = width
        self.column = {key: i for i, (key, _, _) in enumerate(lanes)}

    def do(self, lane, text, key=None):
        self.steps.append(dict(lane=lane, text=text, key=key))

    def check(self, lane, text, refused=None, key=None, jump=None, guard="non"):
        """Décision : « refused » termine l'échange avec cette réponse, « jump » mène à une autre étape."""
        self.steps.append(dict(lane=lane, text=text, key=key, refused=refused, jump=jump, guard=guard))

    def loop(self, key):
        """Au lieu de se terminer, l'activité reprend à cette étape."""
        self.back = key

    back = None

    def parts(self, limit=450):
        """Découpe entre deux étapes, en morceaux de hauteur voisine qui tiennent chacun sur un écran."""
        self.svg()
        cuts = [HEAD] + [s["bottom"] + 16 for s in self.steps[:-1]] + [self.height]

        def split(size):
            pieces, start = [], 0
            for i in range(1, len(cuts)):
                if cuts[i] - cuts[start] > size and i - 1 > start:
                    pieces.append((cuts[start], cuts[i - 1]))
                    start = i - 1
            return pieces + [(cuts[start], cuts[-1])]
        count = len(split(limit))
        size = next(h for h in range(150, limit + 1, 5) if len(split(h)) == count and max(b - t for t, b in split(h)) <= h)
        return [self.svg(piece) for piece in split(size)]

    def svg(self, piece=None):
        """piece : (haut, bas) de la partie à dessiner, sous l'en-tête des couloirs."""
        out, head, y = [], [], HEAD + TOP + 34
        places = {}
        for s in self.steps:
            s["x"] = MARGIN + (self.column[s["lane"]] + .5) * self.lane_w
            s["bw"] = self.lane_w - 26
            s["lines"] = wrap(s["text"], s["bw"] - 14, 13.5)
            s["h"] = 17 * len(s["lines"]) + 16
            s["y"] = y
            s["decision"] = "guard" in s
            s["bottom"] = y + s["h"] + (40 if s["decision"] else 0)
            y = s["bottom"] + GAP
            places[s["key"]] = s
        height = self.height = y + (0 if self.back else 10)

        for i, (_, name, slug) in enumerate(self.lanes):
            x = MARGIN + i * self.lane_w
            out.append(f'<rect x="{x:g}" y="0" width="{self.lane_w:g}" height="{height:g}" fill="{"#f3f7f5" if i % 2 else "#fff"}" stroke="#b9c6c1"/>')
            head.append(f'<rect x="{x:g}" y="0" width="{self.lane_w:g}" height="{HEAD}" fill="#dde8e4" stroke="#b9c6c1"/>')
            shift = 28 if slug else 0
            text_w = len(name) * 7.8
            left = x + (self.lane_w - text_w - shift) / 2
            if slug:
                head.append(logo(slug, left, HEAD / 2 - 11))
            head.append(f'<text x="{left + shift + text_w / 2:g}" y="{HEAD / 2 + 5}" text-anchor="middle" font-weight="600">{escape(name)}</text>')

        def line(points, color=INK):
            out.append(f'<polyline points="{" ".join(f"{a:g},{b:g}" for a, b in points)}" fill="none" stroke="{color}" stroke-width="1.3" marker-end="url(#{"solid" if color == INK else "red"})"/>')

        first = self.steps[0]
        out.append(f'<circle cx="{first["x"]:g}" cy="{HEAD + 24}" r="9" fill="{INK}"/>')
        line([(first["x"], HEAD + 33), (first["x"], first["y"])])
        for a, b in zip(self.steps, self.steps[1:]):
            if a["x"] == b["x"]:
                line([(a["x"], a["bottom"]), (b["x"], b["y"])])
            else:
                mid = b["y"] - 15
                line([(a["x"], a["bottom"]), (a["x"], mid), (b["x"], mid), (b["x"], b["y"])])
        last = self.steps[-1]
        if self.back:
            target, low = places[self.back], last["bottom"] + 18
            line([(last["x"], last["bottom"]), (last["x"], low), (11, low), (11, target["y"] + target["h"] / 2), (target["x"] - target["bw"] / 2, target["y"] + target["h"] / 2)])
        else:
            line([(last["x"], last["bottom"]), (last["x"], last["bottom"] + 22)])
            out.append(f'<circle cx="{last["x"]:g}" cy="{last["bottom"] + 32:g}" r="10" fill="#fff" stroke="{INK}" stroke-width="1.5"/><circle cx="{last["x"]:g}" cy="{last["bottom"] + 32:g}" r="5.5" fill="{INK}"/>')

        for s in self.steps:
            x, top, bw, h = s["x"], s["y"], s["bw"], s["h"]
            out.append(f'<rect x="{x - bw / 2:g}" y="{top:g}" width="{bw:g}" height="{h}" rx="12" fill="{"#fff6d6" if s["decision"] else "#e3f1fb"}" stroke="{INK}"/>')
            for i, text in enumerate(s["lines"]):
                out.append(f'<text x="{x:g}" y="{top + 21 + i * 17:g}" text-anchor="middle" font-size="13.5">{escape(text)}</text>')
            if not s["decision"]:
                continue
            c = top + h + 26
            out.append(f'<path d="M{x:g} {top + h}V{c - 14:g}" stroke="{INK}" stroke-width="1.3"/>')
            out.append(f'<path d="M{x:g} {c - 14:g}l16 14l-16 14l-16 -14z" fill="#fff6d6" stroke="{INK}" stroke-width="1.3"/>')
            other = "oui" if s["guard"] == "non" else "non"
            out.append(f'<text x="{x - 8:g}" y="{c + 26:g}" text-anchor="end" font-size="12">{other}</text>')
            out.append(f'<text x="{x + 27:g}" y="{c - 6:g}" text-anchor="middle" font-size="12">{s["guard"]}</text>')
            if s["jump"]:
                target, side = places[s["jump"]], x + bw / 2 + 7
                into = target["y"] + target["h"] / 2
                edge = target["x"] + target["bw"] / 2 * (1 if target["x"] <= x else -1)
                line([(x + 16, c), (side, c), (side, into), (edge, into)])
            else:
                e = x + 50
                line([(x + 16, c), (e - 9, c)], RED)
                out.append(f'<circle cx="{e:g}" cy="{c:g}" r="9" fill="#fff" stroke="{RED}" stroke-width="1.6"/><path d="M{e - 6:g} {c - 6:g}l12 12m0 -12l-12 12" stroke="{RED}" stroke-width="1.6"/>')
                short = e + 13 + len(s["refused"]) * 7.2 < x + self.lane_w / 2
                out.append(f'<text x="{e + 13 if short else e:g}" y="{c + 5 if short else c + 23:g}" text-anchor="{"start" if short else "middle"}" font-size="12.5" font-weight="600" fill="{RED}">{escape(s["refused"])}</text>')

        body = "\n".join(out)
        if piece:
            top, bottom = piece
            height = HEAD + bottom - top
            body = (f'<clipPath id="part"><rect y="{top:g}" width="{self.w}" height="{bottom - top:g}"/></clipPath>'
                    f'<g transform="translate(0 {HEAD - top:g})"><g clip-path="url(#part)">{body}</g></g>')
        ly = height + 24
        legend = (f'<circle cx="20" cy="{ly}" r="7" fill="{INK}"/><text x="34" y="{ly + 4}">Début</text>'
                  f'<circle cx="104" cy="{ly}" r="8" fill="#fff" stroke="{INK}"/><circle cx="104" cy="{ly}" r="4.5" fill="{INK}"/><text x="118" y="{ly + 4}">Fin normale</text>'
                  f'<circle cx="222" cy="{ly}" r="8" fill="#fff" stroke="{RED}" stroke-width="1.5"/><path d="M217 {ly - 5}l10 10m0 -10l-10 10" stroke="{RED}" stroke-width="1.5"/><text x="236" y="{ly + 4}">Refus : l\'échange s\'arrête</text>'
                  f'<path d="M414 {ly - 9}l10 9l-10 9l-10 -9z" fill="#fff6d6" stroke="{INK}"/><text x="430" y="{ly + 4}">Décision</text>')
        red = f'<defs><marker id="red" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1.500l9 4.500l-9 4.500z" fill="{RED}"/></marker></defs>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {height + 46:g}" role="img" aria-label="{escape(self.title, quote=True)}" '
                f'font-family="\'Segoe UI\', Roboto, \'Helvetica Neue\', Arial, sans-serif" font-size="14" fill="{INK}">\n<title>{escape(self.title)}</title>\n{MARKERS}{red}\n'
                f'<rect width="{self.w}" height="{height + 46:g}" fill="#fff"/>\n{body}\n' + "\n".join(head) + f'\n<g font-size="12.5">{legend}</g>\n</svg>\n')
