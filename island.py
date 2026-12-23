"""Draws the GitHub contribution calendar as a floating island of blocks.

One column of cubes per day: no commits is water, busier days stand taller. Standard library only.

    python3 island.py <login> [--data calendar.json]    # reads GITHUB_TOKEN unless --data is given
"""
import json
import math
import os
import sys
import urllib.request
from datetime import date

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}"""

# Fewest contributions for a column of 1, 2, 3... cubes.
STEPS = (1, 5, 10, 20, 32, 45)

DAY = {
    "sky": ["#a9d3ec", "#b7dbf0", "#c6e4f3", "#d6ecf5"], "cloud": "#ffffff", "cloud2": "#e6f1f6",
    "ink": "#17324a", "soft": "#31536b", "lift": "#ffffff", "orb": "#ffe08a", "orb2": "#fff0bd",
    "water": ("#4f9fd6", "#3b86bd", "#3277ab"), "glint": "#a9d8f2",
    "sand": ("#e9d9a0", "#d0bd82", "#b9a66e"), "grass": ("#7cbc55", "#62a041", "#528a36"),
    "dirt": ("#9b7049", "#8a623f", "#745135"), "stone": ("#adb0b2", "#929597", "#7c7f82"),
    "snow": ("#fbfdfd", "#dfe8ec", "#c6d2d9"), "leaf": ("#4c9440", "#3d7d34", "#32692b"),
    "wood": "#6b4a2d", "glow": None,
}
NIGHT = {
    "sky": ["#0d1626", "#101b2e", "#142238", "#192a43"], "cloud": "#22344f", "cloud2": "#1c2c45",
    "ink": "#eef3f8", "soft": "#a9bbce", "lift": "#2c4465", "orb": "#f1edda", "orb2": "#d5d0bb",
    "water": ("#24598a", "#1b4870", "#173e61"), "glint": "#5f9bc9",
    "sand": ("#a3966e", "#8b7f5b", "#766b4c"), "grass": ("#467a3b", "#38652f", "#2e5427"),
    "dirt": ("#64492f", "#563e29", "#473322"), "stone": ("#757b84", "#61666f", "#50555d"),
    "snow": ("#ccd8e3", "#a9b7c5", "#8f9eae"), "leaf": ("#2f6330", "#265228", "#1f4421"),
    "wood": "#46311f", "glow": "#ffc65c",
}

FONT = {k: v.split() for k, v in {
    "A": "0110 1001 1111 1001 1001", "B": "1110 1001 1110 1001 1110", "C": "0111 1000 1000 1000 0111",
    "D": "1110 1001 1001 1001 1110", "E": "1111 1000 1110 1000 1111", "F": "1111 1000 1110 1000 1000",
    "G": "0111 1000 1011 1001 0111", "H": "1001 1001 1111 1001 1001", "I": "111 010 010 010 111",
    "J": "0011 0001 0001 1001 0110", "K": "1001 1010 1100 1010 1001", "L": "1000 1000 1000 1000 1111",
    "M": "10001 11011 10101 10001 10001", "N": "10001 11001 10101 10011 10001", "O": "0110 1001 1001 1001 0110",
    "P": "1110 1001 1110 1000 1000", "Q": "0110 1001 1001 1010 0101", "R": "1110 1001 1110 1010 1001",
    "S": "0111 1000 0110 0001 1110", "T": "11111 00100 00100 00100 00100", "U": "1001 1001 1001 1001 0110",
    "V": "10001 10001 10001 01010 00100", "W": "10001 10001 10101 11011 10001", "X": "1001 1001 0110 1001 1001",
    "Y": "10001 01010 00100 00100 00100", "Z": "1111 0001 0110 1000 1111", "0": "0110 1001 1001 1001 0110",
    "1": "010 110 010 010 111", "2": "1110 0001 0110 1000 1111", "3": "1110 0001 0110 0001 1110",
    "4": "1001 1001 1111 0001 0001", "5": "1111 1000 1110 0001 1110", "6": "0110 1000 1110 1001 0110",
    "7": "1111 0001 0010 0100 0100", "8": "0110 1001 0110 1001 0110", "9": "0110 1001 0111 0001 0110",
    ",": "00 00 00 01 10", " ": "00 00 00 00 00",
}.items()}
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-island"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def calendar(payload):
    """(total, [(week index, weekday, date, count)]) from the API's answer; raises if it holds no calendar."""
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise ValueError(f"no calendar in the answer: {payload.get('errors')}")
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for w, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            day = date.fromisoformat(d["date"])
            days.append((w, d.get("weekday", day.isoweekday() % 7), day, d["contributionCount"]))
    if not days:
        raise ValueError("the calendar is empty")
    return cal["totalContributions"], days


def level(count):
    return sum(count >= s for s in STEPS)


def material(h):
    return ("water", "sand", "grass", "grass", "stone", "stone", "snow")[h]


def noise(*key):
    n = 2166136261
    for k in key:
        n = ((n ^ (k + 77)) * 16777619) & 0xFFFFFFFF
    n ^= n >> 15
    return (n * 2246822519 & 0xFFFFFFFF) / 2**32


def shade(colour, by):
    return "#" + "".join(f"{round(int(colour[i:i + 2], 16) * by):02x}" for i in (1, 3, 5))


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace("-0.", "-.") or "0"


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{fill}"{extra}/>'


def text_width(text, px):
    return (sum(len(FONT[c][0]) + 1 for c in text) - 1) * px


def text(x, y, value, px, fill):
    """Pixel lettering as one path: an SVG in a README cannot load a font."""
    d = ""
    for c in value:
        for r, row in enumerate(FONT[c]):
            i = 0
            while i < len(row):
                run = len(row[i:]) - len(row[i:].lstrip("1"))
                if run:
                    d += f"M{num(x + i * px)} {num(y + r * px)}h{num(run * px)}v{num(px)}h-{num(run * px)}z"
                i += run or 1
        x += (len(FONT[c][0]) + 1) * px
    return f'<path d="{d}" fill="{fill}"/>'


class Island:
    def __init__(self, days, total, pal, width, height, size, turn, origin, name, phone):
        self.days, self.total, self.pal = days, total, pal
        self.W, self.H, self.name, self.phone = width, height, name, phone
        t, tilt = math.radians(turn), math.radians(35)
        self.a = (size * math.cos(t), size * math.sin(t) * math.sin(tilt))   # one week along
        self.b = (-size * math.sin(t), size * math.cos(t) * math.sin(tilt))  # one day along
        self.u = size * math.cos(tilt)                                       # one cube up
        self.o = origin
        first = days[0][0]
        self.col = {(w - first, d): (day, n, level(n)) for w, d, day, n in days}
        self.weeks = max(w for w, _ in self.col) + 1
        self.paint = {}  # colour -> class name

    def at(self, w, d, z=0.0):
        return (self.o[0] + w * self.a[0] + d * self.b[0],
                self.o[1] + w * self.a[1] + d * self.b[1] - z * self.u)

    def quad(self, p, v1, v2, fill):
        name = self.paint.setdefault(fill, f"p{len(self.paint)}")
        return (f'<path class="{name}" d="M{num(p[0])} {num(p[1])}l{num(v1[0])} {num(v1[1])} '
                f'{num(v2[0])} {num(v2[1])} {num(-v1[0])} {num(-v1[1])}z"/>')

    def front(self, w, d, z, fill, h=1.0):
        return self.quad(self.at(w, d + 1, z), self.a, (0, h * self.u), fill)

    def side(self, w, d, z, fill, h=1.0):
        return self.quad(self.at(w + 1, d, z), self.b, (0, h * self.u), fill)

    def column(self, w, d):
        day, count, h = self.col[w, d]
        pal, kind, out = self.pal, material(h), []
        ahead, right = self.col.get((w, d + 1)), self.col.get((w + 1, d))
        sink = 0.3 if h == 0 else 0
        # Underside, only along the island's two visible edges, ragged like a torn-off chunk.
        depth = 3 + int(noise(w, d) * 2.6)
        for k in range(1, depth + 1):
            mat = pal["water"] if h == 0 and k == 1 else pal["dirt"] if k < 3 else pal["stone"]
            mat = [shade(c, 1 - 0.07 * ((k + w + d) % 2)) for c in mat]
            top, tall = (-sink, 1 - sink) if k == 1 else (1 - k, 1)
            if ahead is None:
                out.append(self.front(w, d, top, mat[1], tall))
            if right is None:
                out.append(self.side(w, d, top, mat[2], tall))
        for k in range(1, h + 1):
            mat = pal[kind] if k == h else pal["dirt"] if h < 4 else pal["stone"]
            for seen, face, tone in ((ahead, self.front, 1), (right, self.side, 2)):
                if seen is not None and seen[2] >= k:
                    continue
                low = seen is not None and seen[2] == 0 and k == 1
                if k == h and kind in ("grass", "snow"):
                    under = pal["dirt"] if kind == "grass" else pal["stone"]
                    out.append(face(w, d, k, under[tone], 1.3 if low else 1))
                    out.append(face(w, d, k, mat[tone], 0.38))
                else:
                    out.append(face(w, d, k, shade(mat[tone], 1 - 0.09 * ((k + w + d) % 2)), 1.3 if low else 1))
        out.append(self.quad(self.at(w, d, h - sink), self.a, self.b, pal[kind][0]))
        n = noise(w, d, 5)
        if h == 0 and n < 0.3:
            x, y = self.at(w + 0.3, d + 0.5, -sink)
            out.append(rect(x - 2, y, self.a[0] * 0.45, 1.6, pal["glint"], f' class="w" style="animation-delay:-{num(n * 12)}s"'))
        elif kind == "grass" and n < 0.3:
            out.append(self.tree(w, d, h))
        elif h >= 5 and pal["glow"]:
            x, y = self.at(w + 0.5, d + 0.5, h)
            out.append(rect(x - 6, y - 10, 12, 12, pal["glow"], ' opacity=".28"') + rect(x - 2.5, y - 6.5, 5, 6.5, pal["glow"]))
        return "".join(out)

    def cube(self, w, d, z, size, mat):
        """A free-standing cube of `size`, its base centred on (w, d) at height z."""
        r, a, b = size / 2, [c * size for c in self.a], [c * size for c in self.b]
        up = (0, size * self.u)
        return (self.quad(self.at(w - r, d + r, z + size), a, up, mat[1])
                + self.quad(self.at(w + r, d - r, z + size), b, up, mat[2])
                + self.quad(self.at(w - r, d - r, z + size), a, b, mat[0]))

    def tree(self, w, d, h):
        x, y = self.at(w + 0.5, d + 0.5, h)
        trunk = rect(x - 1.6, y - 0.6 * self.u, 3.2, 0.65 * self.u, self.pal["wood"])
        return trunk + self.cube(w + 0.5, d + 0.5, h + 0.5, 0.72, self.pal["leaf"]) + \
            self.cube(w + 0.5, d + 0.5, h + 1.2, 0.4, self.pal["leaf"])

    def player(self, w, d):
        x, y = self.at(w + 0.5, d + 0.5, self.col[w, d][2])
        s = self.u / 14
        parts = ((-3, -8, 2.6, 8, "#2f3f73"), (0.4, -8, 2.6, 8, "#2f3f73"), (-3.6, -17, 7.2, 9.4, "#ff6a2b"),
                 (-5.6, -17, 2, 8, "#d99b70"), (3.6, -17, 2, 8, "#d99b70"), (-3.6, -24, 7.2, 7, "#e0a77e"),
                 (-3.6, -25, 7.2, 2.8, "#2a1c16"), (-1.8, -21, 1.3, 1.5, "#20242c"), (1.2, -21, 1.3, 1.5, "#20242c"))
        return "".join(rect(x + a * s, y + b * s, c * s, e * s, f) for a, b, c, e, f in parts)

    def cloud(self, x, y, s, cls):
        c, c2 = self.pal["cloud"], self.pal["cloud2"]
        return (f'<g class="{cls}">' + rect(x + 2 * s, y - s, 5 * s, s, c) + rect(x, y, 10 * s, 1.3 * s, c)
                + rect(x, y + 1.3 * s, 10 * s, 0.5 * s, c2) + "</g>")

    def draw(self):
        pal, W, H = self.pal, self.W, self.H
        band = H / len(pal["sky"])
        out = [rect(0, i * band, W, band + 1, c) for i, c in enumerate(pal["sky"])]
        if pal["glow"]:
            out += [rect(noise(i, 1) * W, noise(i, 2) * H * 0.8, 2, 2, "#dfe8f5", f' opacity="{num(0.3 + noise(i, 3) * 0.6)}"')
                    for i in range(40 if self.phone else 90)
                    if noise(i, 2) * H * 0.8 > (125 if self.phone else 160) or noise(i, 1) * W > (380 if self.phone else 470)]
        r = 30 if self.phone else 44
        x, y = W - r - (26 if self.phone else 58), 24 if self.phone else 34
        out.append(rect(x, y, r, r, pal["orb"]) + rect(x + r * 0.18, y + r * 0.18, r * 0.4, r * 0.4, pal["orb2"]))
        spots = ((268, 128, 6), (24, 410, 5)) if self.phone else ((520, 50, 9), (720, 112, 7), (70, 372, 8), (330, 436, 6))
        out += [self.cloud(*c, "c" if i % 2 else "c d") for i, c in enumerate(spots)]

        last = max(self.col, key=lambda k: self.col[k][0])
        for w in range(self.weeks):
            week = [self.column(w, d) + (self.player(w, d) if (w, d) == last else "") for d in range(7) if (w, d) in self.col]
            out.append(f'<g class="r" style="animation-delay:{w * (45 if self.phone else 22)}ms">{"".join(week)}</g>')

        px = 2 if self.phone else 2.2
        seen, edge = None, -99
        for w in range(self.weeks):
            day = next(self.col[w, d][0] for d in range(7) if (w, d) in self.col)
            if day.month != seen and day.day <= 7:
                x, y = self.at(w, 7, -5.9)
                if x > edge and x + text_width("MMM", px) < W - 8:
                    out.append(text(x, y, MONTHS[day.month - 1], px, pal["soft"]))
                    edge = x + 40
            seen = day.month if day.day <= 7 else seen

        big, small, left = (8, 2, 20) if self.phone else (12, 2.6, 36)
        top = 24 if self.phone else 34
        out.append(text(left, top + big * 0.45, self.name, big, pal["lift"]) + text(left, top, self.name, big, pal["ink"]))
        line = top + big * 5 + (16 if self.phone else 22)
        out.append(text(left, line, f"{self.total:,} CONTRIBUTIONS IN THE LAST YEAR", small, pal["ink"]))
        best = max(self.col.values(), key=lambda c: c[1])
        if best[1]:
            note = f"TALLEST DAY {best[0].day} {MONTHS[best[0].month - 1]} WITH {best[1]}"
            out.append(text(left, line + small * 8, note, small, pal["soft"]))

        # The blocks never start hidden: a browser that delays the animation must still show an island.
        style = ("@keyframes r{from{transform:translateY(26px)}}@keyframes c{to{transform:translateX(26px)}}"
                 "@keyframes w{50%{opacity:.15}}.r{animation:r .6s cubic-bezier(.2,.8,.3,1) backwards}"
                 ".c{animation:c 24s ease-in-out infinite alternate}.d{animation-direction:alternate-reverse}"
                 ".w{animation:w 4s steps(3) infinite}@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
        style += "".join(f".{n}{{fill:{c};stroke:{c};stroke-width:.5}}" for c, n in self.paint.items())
        label = f"{self.name.title()}: {self.total:,} contributions in the last year, drawn as an island of blocks"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
                f"<title>{label}</title><style>{style}</style>{''.join(out)}</svg>\n")


def pictures(total, days, name="TANUSH"):
    final = days[-1][0]
    recent = [d for d in days if d[0] > final - 18]
    for mode, pal in (("day", DAY), ("night", NIGHT)):
        yield f"island-{mode}.svg", Island(days, total, pal, 960, 500, 17, 20, (76, 166), name, False).draw()
        yield f"island-phone-{mode}.svg", Island(recent, total, pal, 400, 440, 18.4, 30, (88, 188), name, True).draw()


def main(argv):
    if "--data" in argv:
        with open(argv[argv.index("--data") + 1]) as f:
            payload = json.load(f)
    else:
        payload = fetch(argv[0], os.environ["GITHUB_TOKEN"])
    total, days = calendar(payload)
    # Everything is drawn before anything is written, so a failure leaves the old pictures in place.
    drawn = list(pictures(total, days))
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
    os.makedirs(folder, exist_ok=True)
    for name, svg in drawn:
        with open(os.path.join(folder, name), "w") as f:
            f.write(svg)
        print(f"{name}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
