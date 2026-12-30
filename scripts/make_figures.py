"""README figures for the $96,700 template finding: static SVGs, one light and one dark per chart.

Computed from the same code as the findings (ppp_templates.templates(), the platform-check query),
so the charts match the write-up by construction. Aggregates only: no names, no loan numbers.

  figures/spike-{light,dark}.svg     loans per $25 implied-income bin around $96,700 (local extract)
  figures/lenders-{light,dark}.svg   $96,700 loans per 1,000, Charleston area vs rest of SC+NC, by lender
  figures/weekly-{light,dark}.svg    local $96,700 loans by week approved

Usage: python3 scripts/make_figures.py      (needs data/raw/ppp_local_240930.csv and data/ledger.duckdb)
"""
import collections, datetime, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ppp_common import load
from ppp_templates import BIN, eligible, implied_income, templates
import template_platform_check as pc
import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
TEMPLATE = 96700
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
# Surfaces match GitHub's light and dark page backgrounds. Series colours are the dataviz reference
# palette's slots 1 (blue, comparison) and 2 (orange, the $96,700 template), validated for both modes.
THEMES = {
    "light": dict(mode="light", bg="#ffffff", text="#1f2328", text2="#59636e", grid="#e6eaef", axis="#8c959f",
                  blue="#257de0", orange="#f47230"),
    "dark": dict(mode="dark", bg="#0d1117", text="#f0f6fc", text2="#9198a1", grid="#262c36", axis="#656c76",
                 blue="#338ced", orange="#e76624"),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h, t, title, desc):
        self.w, self.h, self.t = w, h, t
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                      f'role="img" font-family="{FONT}">', f"<title>{esc(title)}</title>", f"<desc>{esc(desc)}</desc>",
                      f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>']

    def text(self, x, y, s, size=12, color=None, anchor="start", weight="normal"):
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color or self.t["text"]}" '
                          f'text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, color, width=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                          f'stroke-width="{width}"{d}/>')

    def vbar(self, x, base, w, h, color):
        """Vertical bar anchored to the baseline, rounded data end (top)."""
        if h <= 0:
            return
        r = min(4, w / 2, h)
        y = base - h
        self.parts.append(f'<path d="M{x:.1f},{base:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} '
                          f'H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{base:.1f} Z" fill="{color}"/>')

    def hbar(self, x, y, w, h, color):
        """Horizontal bar anchored at x, rounded data end (right)."""
        w = max(w, 1.5)
        r = min(4, h / 2, w)
        self.parts.append(f'<path d="M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} '
                          f'V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z" fill="{color}"/>')

    def swatch(self, x, y, color, label):
        self.parts.append(f'<rect x="{x}" y="{y - 9}" width="10" height="10" rx="2" fill="{color}"/>')
        self.text(x + 15, y, label, 12, self.t["text2"])

    def save(self, path):
        path.write_text("\n".join(self.parts + ["</svg>"]) + "\n")


def spike_data(rows):
    counts = collections.Counter(round(implied_income(r) / BIN) * BIN for r in rows if eligible(r))
    xs = [TEMPLATE + k * BIN for k in range(-40, 41)]
    nbr = [counts.get(TEMPLATE + k * BIN, 0) for k in range(-40, 41) if abs(k) > 2]
    return xs, [counts.get(x, 0) for x in xs], sum(nbr) / len(nbr)


def draw_spike(t, xs, ys, expected, n_elig):
    W, H, L, R, T, B = 760, 340, 56, 24, 72, 48
    s = Svg(W, H, t, "One income figure, 194 loans",
            f"Bar chart. Loans by the annual income their amount implies, in $25 bins from $95,700 to $97,700. "
            f"The $96,700 bin holds {ys[40]} loans; neighbouring bins average {expected:.1f}.")
    s.text(L, 28, "One income figure, 194 loans", 17, weight="600")
    s.text(L, 48, f"PPP loans in the four focus counties by the annual income each loan amount implies "
                  f"($25 bins; non-round amounts only)", 12, t["text2"])
    pw, ph, base = W - L - R, H - T - B, H - B
    ymax = 200
    for v in range(0, ymax + 1, 50):
        y = base - ph * v / ymax
        s.line(L, y, W - R, y, t["grid"] if v else t["axis"])
        s.text(L - 8, y + 4, f"{v}", 11, t["text2"], "end")
    step = pw / len(xs)
    for i, (x, n) in enumerate(zip(xs, ys)):
        s.vbar(L + i * step + 1, base, step - 2, ph * min(n, ymax) / ymax, t["orange"] if x == TEMPLATE else t["blue"])
    ey = base - ph * expected / ymax
    s.line(L, ey, W - R, ey, t["text2"], 1, "4 3")
    s.line(W - R - 250, T + 58, W - R - 226, T + 58, t["text2"], 1, "4 3")
    s.text(W - R - 220, T + 62, f"neighbouring bins average ≈ {expected:.0f} loans", 11, t["text2"])
    sx = L + 40 * step + step / 2
    top = base - ph * ys[40] / ymax
    s.text(sx + 10, top + 14, f"{ys[40]} loans at $96,700", 13, t["text"], "start", "600")
    for k in (-40, -20, 0, 20, 40):
        x = L + (40 + k) * step + step / 2
        s.line(x, base, x, base + 4, t["axis"])
        s.text(x, base + 18, f"${TEMPLATE + k * BIN:,}", 11, t["text2"], "middle")
    s.text(L + pw / 2, H - 8, "Implied annual income", 11, t["text2"], "middle")
    return s


def lender_data():
    con = duckdb.connect(str(pc.DB), read_only=True)
    rows = []
    for lender, tl, tt, rl, rt in con.execute(pc.Q).fetchall():
        rows.append(dict(lender=lender, tri_n=tl, tri_t=tt, rest_n=rl, rest_t=rt,
                         a=1000 * tt / tl, b=1000 * rt / rl))
    named = sorted([r for r in rows if r["lender"] != "all other lenders"], key=lambda r: -r["a"])
    return named + [r for r in rows if r["lender"] == "all other lenders"]


def draw_lenders(t, data):
    W, L, R, T = 760, 150, 70, 88
    rowh, barh = 46, 13
    H = T + rowh * len(data) + 40
    s = Svg(W, H, t, "Within every lender, $96,700 is a Charleston-area figure",
            "Horizontal bar chart. $96,700-template loans per 1,000 one-person 2021 loans, Charleston tri-county vs "
            "the rest of SC and NC, for four online lenders and all other lenders combined. " +
            "; ".join(f"{d['lender']}: {d['a']:.1f} vs {d['b']:.1f}" for d in data) + ".")
    s.text(24, 28, "Within every lender, $96,700 is a Charleston-area figure", 17, weight="600")
    s.text(24, 48, "$96,700-template loans per 1,000 one-person loans approved in 2021, SC + NC", 12, t["text2"])
    s.swatch(24, 72, t["orange"], "Charleston, Berkeley, Dorchester counties")
    s.swatch(300, 72, t["blue"], "Rest of South Carolina and North Carolina")
    pw = W - L - R
    xmax = 90
    base_y = T + rowh * len(data)
    for v in range(0, xmax + 1, 30):
        x = L + pw * v / xmax
        s.line(x, T - 6, x, base_y, t["grid"] if v else t["axis"])
        s.text(x, base_y + 16, f"{v}", 11, t["text2"], "middle")
    s.text(W - R, 72, "Ratio", 12, t["text2"], "end")
    for i, d in enumerate(data):
        y = T + i * rowh + 6
        name = d["lender"].replace(" SBF", "").replace(" Capital", "")
        name = "All other lenders" if name == "all other lenders" else name
        s.text(L - 10, y + barh + 4, name, 13, t["text"], "end")
        s.hbar(L, y, pw * d["a"] / xmax, barh, t["orange"])
        s.text(L + pw * d["a"] / xmax + 6, y + barh - 2, f"{d['a']:.1f}", 11, t["text"])
        s.hbar(L, y + barh + 3, pw * d["b"] / xmax, barh, t["blue"])
        s.text(L + pw * d["b"] / xmax + 6, y + 2 * barh + 1, f"{d['b']:.1f}", 11, t["text2"])
        ratio = d["a"] / d["b"] if d["b"] else float("inf")
        s.text(W - R + 50, y + barh + 4, f"{ratio:.0f}×", 13, t["text"], "end", "600")
    return s


def weekly_data(rows, loans):
    ds = [datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date() for r in rows if r["LoanNumber"] in loans]
    monday = lambda d: d - datetime.timedelta(days=d.weekday())
    c = collections.Counter(map(monday, ds))
    w0, w1 = min(c), max(c)
    weeks = [w0 + datetime.timedelta(weeks=k) for k in range((w1 - w0).days // 7 + 1)]
    return weeks, [c.get(w, 0) for w in weeks], min(ds), max(ds)


def draw_weekly(t, weeks, ys, d0, d1):
    W, H, L, R, T, B = 760, 300, 56, 24, 72, 44
    s = Svg(W, H, t, "Approved in a burst",
            f"Column chart. Local $96,700-template loans by week approved, {d0:%b %d, %Y} to {d1:%b %d, %Y}. "
            + "; ".join(f"week of {w:%b %d}: {n}" for w, n in zip(weeks, ys)) + ".")
    s.text(L, 28, "Approved in a burst", 17, weight="600")
    s.text(L, 48, f"Local $96,700 loans by week approved: all {sum(ys)} between {d0:%b %-d} and {d1:%b %-d, %Y}",
           12, t["text2"])
    pw, ph, base = W - L - R, H - T - B, H - B
    ymax = max(10, ((max(ys) + 9) // 10) * 10)
    for v in range(0, ymax + 1, 10 if ymax <= 50 else 20):
        y = base - ph * v / ymax
        s.line(L, y, W - R, y, t["grid"] if v else t["axis"])
        s.text(L - 8, y + 4, f"{v}", 11, t["text2"], "end")
    step = pw / len(weeks)
    peak = max(range(len(ys)), key=ys.__getitem__)
    for i, (w, n) in enumerate(zip(weeks, ys)):
        x = L + i * step
        s.vbar(x + 3, base, step - 6, ph * n / ymax, t["orange"])
        if i == peak:
            s.text(x + step / 2, base - ph * n / ymax - 6, f"{n}", 11, t["text"], "middle", "600")
        if w.day <= 7 or i == 0:
            s.text(x + step / 2, base + 18, f"{w:%b %-d}", 11, t["text2"], "middle")
    s.text(L + pw / 2, H - 6, "Week approved", 11, t["text2"], "middle")
    return s


def draw_status(t):
    """'Where it stands' diagram: established -> open question -> follow-up (checked / pending) -> next."""
    W, H = 760, 300
    s = Svg(W, H, t, "Where it stands",
            "Diagram. Established: 194 loans imply $96,700 where neighbouring figures get about 8; not lender software, "
            "41 to 156 times more common locally; on 10 of 12 loans in a federal fraud case. Open question: 184 loans, "
            "134 borrowers, about $4.05 million outside any known case. Checked: federal court records, no confirmed "
            "charges beyond the known case. Waiting on: local business records. Next: update the findings as records "
            "arrive.")
    tint = {"light": ("#eaf2fd", "#fdf0e9"), "dark": ("#0f2540", "#3a2012")}[t["mode"]]
    styles = {"done": (t["blue"], tint[0], None), "open": (t["orange"], tint[1], None),
              "wait": (t["axis"], t["bg"], "5 4"), "next": (t["axis"], t["bg"], None)}

    def box(x, y, w, h, kind, lines, bold_first=True):
        stroke, fill, dash = styles[kind]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" '
                       f'stroke-width="1.5"{d}/>')
        y0 = y + h / 2 - (len(lines) - 1) * 8 + 4
        for i, ln in enumerate(lines):
            s.text(x + w / 2, y0 + i * 16, ln, 12 if i or not bold_first else 12.5, t["text"] if i == 0 else t["text2"],
                   "middle", "600" if i == 0 and bold_first else "normal")
        return (x, y, w, h)

    def arrow(a, b):
        x1, y1 = a[0] + a[2], a[1] + a[3] / 2
        x2, y2 = b[0], b[1] + b[3] / 2
        mx = (x1 + x2) / 2
        s.parts.append(f'<path d="M{x1:.1f},{y1:.1f} C{mx:.1f},{y1:.1f} {mx:.1f},{y2:.1f} {x2 - 6:.1f},{y2:.1f}" '
                       f'fill="none" stroke="{t["axis"]}" stroke-width="1.2"/>')
        s.parts.append(f'<path d="M{x2 - 7:.1f},{y2 - 4:.1f} L{x2:.1f},{y2:.1f} L{x2 - 7:.1f},{y2 + 4:.1f}" '
                       f'fill="none" stroke="{t["axis"]}" stroke-width="1.2"/>')

    cols = [(16, 186, "ESTABLISHED"), (232, 160, "OPEN QUESTION"), (424, 180, "FOLLOW-UP"), (636, 108, "NEXT")]
    for x, w, head in cols:
        s.text(x + w / 2, 30, head, 11, t["text2"], "middle", "600")
    a1 = box(16, 46, 186, 66, "done", ["194 loans imply $96,700", "neighbours get ≈ 8 each"])
    a2 = box(16, 124, 186, 66, "done", ["Not lender software", "41–156× more common locally"])
    a3 = box(16, 202, 186, 66, "done", ["On 10 of 12 loans", "in a federal fraud case"])
    b = box(232, 112, 160, 90, "open", ["184 loans", "134 borrowers, ≈ $4.05M", "outside any known case"])
    c1 = box(424, 66, 180, 76, "done", ["Court records: checked", "No confirmed charges", "beyond the known case"])
    c2 = box(424, 172, 180, 76, "wait", ["Local records: pending", "Did the businesses", "exist before 2020?"])
    d = box(636, 112, 108, 90, "next", ["Update the", "findings as", "records arrive"], bold_first=False)
    for a in (a1, a2, a3):
        arrow(a, b)
    arrow(b, c1); arrow(b, c2); arrow(c2, d)
    return s


def main():
    OUT.mkdir(exist_ok=True)
    rows = load()
    xs, ys, expected = spike_data(rows)
    n_elig = sum(map(eligible, rows))
    ts, _ = templates(rows)
    t967 = next(t for t in ts if t["income"] == TEMPLATE)
    weeks, wy, d0, d1 = weekly_data(rows, set(t967["loans"]))
    lend = lender_data()
    for mode, t in THEMES.items():
        draw_spike(t, xs, ys, expected, n_elig).save(OUT / f"spike-{mode}.svg")
        draw_lenders(t, lend).save(OUT / f"lenders-{mode}.svg")
        draw_weekly(t, weeks, wy, d0, d1).save(OUT / f"weekly-{mode}.svg")
        draw_status(t).save(OUT / f"status-{mode}.svg")
    print(f"$96,700 bin: {ys[40]} loans; neighbour mean {expected:.2f}; detector n={t967['n']} exp={t967['expected']} p={t967['p']:.1e}")
    print(f"Weeks: {len(weeks)} ({d0} to {d1}); weekly counts {wy}")
    print(f"{'Lender':<20}{'Tri n':>8}{'Tri $96.7k':>11}{'per 1k':>8}{'Rest n':>9}{'Rest $96.7k':>12}{'per 1k':>8}")
    for d in lend:
        print(f"{d['lender']:<20}{d['tri_n']:>8,}{d['tri_t']:>11}{d['a']:>8.1f}{d['rest_n']:>9,}{d['rest_t']:>12}{d['b']:>8.2f}")
    print(f"Wrote 8 SVGs to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
