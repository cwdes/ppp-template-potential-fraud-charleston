"""README figures for the $96,700 template finding: static SVGs, one light and one dark per chart.

Computed from the same code as the findings (ppp_templates.templates(), the platform-check query),
so the charts match the write-up by construction. Aggregates only: no names, no loan numbers.

  figures/hero-{light,dark}.svg      every non-round $25 implied-income bin up to $100,000 (local extract)
  figures/spike-{light,dark}.svg     loans per $25 implied-income bin around $96,700 (local extract)
  figures/lenders-{light,dark}.svg   $96,700 loans per 1,000, Charleston area vs rest of SC+NC, by lender
  figures/weekly-{light,dark}.svg    local $96,700 loans by week approved
  figures/status-{light,dark}.svg    where the investigation stands (hand-written text)
  outputs/social-card.{svg,png}      1280x640 link-preview card (PNG needs rsvg-convert; not committed)

Style: one accent (orange) marks the $96,700 loans; everything else is a neutral gray, so the outlier is
the only loud thing on each chart.

Usage: python3 scripts/make_figures.py      (needs data/raw/ppp_local_240930.csv and data/ledger.duckdb)
"""
import collections, datetime, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ppp_common import load
from ppp_templates import BIN, eligible, implied_income, templates
import template_platform_check as pc
import template_detector_recheck as tr
import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
TEMPLATE = 96700
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
# Surfaces match GitHub's light and dark page backgrounds. The accent is the dataviz reference palette's
# slot 2 (orange) for the $96,700 template; context marks are a neutral gray ("highlight one, gray the
# rest"). Checked with the palette validator in both modes: CVD separation accent vs gray >= 13 (protan),
# gray >= 3:1 against the surface; the light-mode orange is 2.9:1, so every orange mark is direct-labelled
# and the numbers are also in the README table. The status diagram still uses the blue.
THEMES = {
    "light": dict(mode="light", bg="#ffffff", text="#1f2328", text2="#59636e", grid="#e6eaef", axis="#8c959f",
                  muted="#8c959f", accent="#f47230", blue="#257de0", orange="#f47230"),
    "dark": dict(mode="dark", bg="#0d1117", text="#f0f6fc", text2="#9198a1", grid="#262c36", axis="#656c76",
                 muted="#6e7681", accent="#e76624", blue="#338ced", orange="#e76624"),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h, t, title, desc, font=FONT):
        self.w, self.h, self.t = w, h, t
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                      f'role="img" font-family="{font}">', f"<title>{esc(title)}</title>", f"<desc>{esc(desc)}</desc>",
                      f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>']

    def text(self, x, y, s, size=12, color=None, anchor="start", weight="normal", spacing=None):
        ls = f' letter-spacing="{spacing}"' if spacing is not None else ""
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color or self.t["text"]}" '
                          f'text-anchor="{anchor}" font-weight="{weight}"{ls}>{esc(s)}</text>')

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


def bin_counts(rows):
    """Loans per $25 implied-income bin, non-round amounts only (the detector's eligible() filter)."""
    return collections.Counter(round(implied_income(r) / BIN) * BIN for r in rows if eligible(r))


def spike_data(counts):
    xs = [TEMPLATE + k * BIN for k in range(-40, 41)]
    nbr = [counts.get(TEMPLATE + k * BIN, 0) for k in range(-40, 41) if abs(k) > 2]
    return xs, [counts.get(x, 0) for x in xs], sum(nbr) / len(nbr)


def hero_stats(counts, t967, rows):
    lo = {x: n for x, n in counts.items() if x <= 100000}
    hi = [n for x, n in counts.items() if x > 100000]
    loans = set(t967["loans"])
    dollars = sum(float(r["CurrentApprovalAmount"] or 0) for r in rows if r["LoanNumber"] in loans)
    # Search-adjusted odds (template_detector_recheck.py): chance that ANY $25 bin reaches this count if each
    # varied like its own neighbours. Published only as a bound, and only if it holds with the fitted tail
    # fattened (size x0.75), the fattest tail the other bins' counts don't contradict.
    p_fit, _ = tr.search_adjusted(counts, counts[TEMPLATE])
    p_fat, _ = tr.search_adjusted(counts, counts[TEMPLATE], size_scale=0.75)
    assert p_fat < 1e-6, f"odds bound no longer holds (x0.75: {p_fat:.1e}); update the hero and card wording"
    return dict(bins=len(counts), shown=len(lo), hidden=len(hi), hidden_max=max(hi), p_fit=p_fit, p_fat=p_fat,
                runner_up=max(n for x, n in counts.items() if x != TEMPLATE), n=counts[TEMPLATE],
                dollars=dollars, people=t967["people"])


ODDS_NOTE = "If $96,700 behaved like the other income figures, the chance any figure would reach 194 loans is " \
            "under 1 in a million."


def tiles(s, items, xs, y, vsize, lsize, gap):
    """Stat tiles: big value in text ink, one or two label lines under it."""
    for (value, lines), x in zip(items, xs):
        s.text(x, y, value, vsize, s.t["text"], weight="700", spacing=-1 if vsize < 60 else -3)
        for i, ln in enumerate(lines):
            s.text(x + 2, y + gap + i * lsize * 1.3, ln, lsize, s.t["text2"])


def skyline(s, counts, st, x0, base, pw, ph, ymax, big=False):
    """Every non-round $25 bin up to $100,000 as a 1px gray line; $96,700 as the one orange bar.
    Shared by the README hero chart and the link-preview card."""
    t = s.t
    k = 1.6 if big else 1.0
    X = lambda inc: x0 + pw * inc / 100000
    Y = lambda n: base - ph * n / ymax
    segs = "".join(f"M{X(x):.1f} {base:.1f}V{Y(n):.1f}" for x, n in sorted(counts.items())
                   if x <= 100000 and x != TEMPLATE)
    s.parts.append(f'<path d="{segs}" stroke="{t["muted"]}" stroke-width="{k:.1f}" fill="none"/>')
    # ceiling: the busiest of all the other bins
    yr = Y(st["runner_up"])
    s.line(x0, yr, X(TEMPLATE) - 8 * k, yr, t["text2"], 1)
    s.line(X(TEMPLATE) + 8 * k, yr, x0 + pw, yr, t["text2"], 1)
    s.text(x0 + 4, yr - 7 * k, f"Busiest of the other {st['bins'] - 1:,} income figures: {st['runner_up']} loans",
           12 * k, t["text2"], weight="500")
    sx, w = X(TEMPLATE), 5 * k
    s.vbar(sx - w / 2, base, w, ph * st["n"] / ymax, t["accent"])
    top = Y(st["n"])
    s.text(sx - 12 * k, top + 15 * k, "$96,700", 17 * k, t["text"], "end", "700")
    s.text(sx - 12 * k, top + 35 * k, f"{st['n']} loans", 14 * k, t["text2"], "end", "500")


def draw_hero(t, counts, st):
    W, H, L, R, T, B = 760, 500, 56, 24, 164, 100
    base, pw, ph, ymax = H - B, W - L - R, H - T - B, 200
    s = Svg(W, H, t, f"${st['dollars'] / 1e6:.1f} million in suspect loans, one income figure",
            f"{st['n']} PPP loans totalling ${st['dollars'] / 1e6:.1f} million, to {st['people']} borrowers, imply the "
            f"same annual income, $96,700. {ODDS_NOTE} Chart of every non-round $25 implied-income bin up to "
            f"$100,000 in the four focus counties' loans ({st['shown']:,} bins drawn): one bin, $96,700, holds "
            f"{st['n']} loans; the busiest of the other {st['bins'] - 1:,} holds {st['runner_up']}. The "
            f"{st['hidden']:,} bins above $100,000 are not drawn; none holds more than {st['hidden_max']}.")
    tiles(s, [(f"{st['n']}", ["loans, one income", "figure: $96,700"]),
              (f"${st['dollars'] / 1e6:.1f}M", ["in suspect loans,", f"to {st['people']} borrowers"]),
              ("<1 in 1M", ["odds any income figure gets", "this busy by coincidence*"])],
          (24, 226, 446), 66, 48, 13.5, 26)
    for v in range(0, ymax + 1, 50):
        y = base - ph * v / ymax
        s.line(L, y, W - R, y, t["grid"] if v else t["axis"])
        s.text(L - 8, y + 4, f"{v}", 11, t["text2"], "end")
    s.text(L - 8, T - 14, "Loans per $25 income bin", 11, t["text2"], "start")
    skyline(s, counts, st, L, base, pw, ph, ymax)
    for v in range(0, 100001, 25000):
        x = L + pw * v / 100000
        s.line(x, base, x, base + 4, t["axis"])
        s.text(x, base + 18, f"${v:,}", 11, t["text2"], "middle" if 0 < v < 100000 else ("start" if v == 0 else "end"))
    s.text(L + pw / 2, base + 38, "Annual income implied by the loan amount (non-round amounts only)", 12, t["text2"],
           "middle")
    s.text(24, H - 28, f"* {ODDS_NOTE}", 10.5, t["text2"])
    s.text(24, H - 12, f"Charleston, Berkeley, Dorchester (SC) and Mecklenburg (NC) counties. Not drawn: the "
                       f"{st['hidden']:,} bins above $100,000 (at most {st['hidden_max']} loans each).",
           10.5, t["text2"])
    return s


def draw_card(t, counts, st):
    """1280x640 link-preview card (GitHub social preview, LinkedIn, Slack). Rendered to PNG locally."""
    W, H, M = 1280, 640, 64
    base, pw, ph, ymax = 556, W - 2 * M, 230, 200
    s = Svg(W, H, t, f"{st['n']} suspect PPP loans, one income figure", "Link-preview card for the $96,700 template write-up.",
            font="'Adwaita Sans', Inter, " + FONT)
    s.text(M, 84, f"{st['n']} suspect PPP loans, one income figure: $96,700", 42, t["text"], weight="700")
    tiles(s, [(f"{st['n']}", ["loans"]),
              (f"${st['dollars'] / 1e6:.1f}M", [f"lent to {st['people']} borrowers"]),
              ("<1 in 1M", ["odds any income figure gets", "this busy by coincidence*"])],
          (M - 4, 330, 700), 214, 104, 24, 40)
    s.line(M, base, W - M, base, t["axis"], 1.5)
    skyline(s, counts, st, M, base, pw, ph, ymax, big=True)
    for v in (0, 50000, 100000):
        s.text(M + pw * v / 100000, base + 28, f"${v:,}", 18, t["text2"], ["start", "middle", "end"][v // 50000])
    s.text(W / 2, H - 18, "* if $96,700 behaved like the other income figures  ·  95% of the loans in the Charleston, "
                          "SC area  ·  public SBA data", 18, t["text2"], "middle")
    return s


def lender_data():
    con = duckdb.connect(str(pc.DB), read_only=True)
    rows = []
    for lender, tl, tt, rl, rt in con.execute(pc.Q).fetchall():
        rows.append(dict(lender=lender, tri_n=tl, tri_t=tt, rest_n=rl, rest_t=rt,
                         a=1000 * tt / tl, b=1000 * rt / rl))
    named = sorted([r for r in rows if r["lender"] != "all other lenders"], key=lambda r: -r["a"])
    return named + [r for r in rows if r["lender"] == "all other lenders"]


def draw_spike(t, xs, ys, expected):
    W, H, L, R, T, B = 760, 360, 56, 24, 84, 52
    s = Svg(W, H, t, "Up close: $96,700 and its neighbours",
            f"Bar chart. Loans by the annual income their amount implies, in $25 bins from $95,700 to $97,700. "
            f"The $96,700 bin holds {ys[40]} loans; neighbouring bins average {expected:.1f}.")
    s.text(24, 32, "Up close: $96,700 and its neighbours", 20, weight="600")
    s.text(24, 56, "Loans per $25 implied-income bin, $95,700 to $97,700, four focus counties (non-round amounts only)",
           13, t["text2"])
    pw, ph, base = W - L - R, H - T - B, H - B
    ymax = 200
    for v in range(0, ymax + 1, 50):
        y = base - ph * v / ymax
        s.line(L, y, W - R, y, t["grid"] if v else t["axis"])
        s.text(L - 8, y + 4, f"{v}", 11, t["text2"], "end")
    step = pw / len(xs)
    for i, (x, n) in enumerate(zip(xs, ys)):
        s.vbar(L + i * step + 1, base, step - 2, ph * min(n, ymax) / ymax, t["accent"] if x == TEMPLATE else t["muted"])
    sx = L + 40 * step + step / 2
    top = base - ph * ys[40] / ymax
    s.text(sx + 12, top + 15, f"{ys[40]} loans at $96,700", 15, t["text"], "start", "700")
    ey = base - ph * expected / ymax
    s.line(L, ey, sx - step, ey, t["text2"], 1)
    s.line(sx + step, ey, W - R, ey, t["text2"], 1)
    s.text(L + 4, base - ph * 32 / ymax, f"Neighbouring bins average ≈ {expected:.0f} loans", 13, t["text2"],
           "start", "500")
    for k in (-40, -20, 0, 20, 40):
        x = L + (40 + k) * step + step / 2
        s.line(x, base, x, base + 4, t["axis"])
        s.text(x, base + 18, f"${TEMPLATE + k * BIN:,}", 11, t["text2"], "middle")
    s.text(L + pw / 2, H - 10, "Implied annual income", 12, t["text2"], "middle")
    return s


def draw_lenders(t, data):
    W, L, R, T = 760, 150, 84, 104
    rowh, barh = 52, 16
    H = T + rowh * len(data) + 44
    lo, hi = min(d["a"] / d["b"] for d in data[:-1]), max(d["a"] / d["b"] for d in data[:-1])
    s = Svg(W, H, t, f"Same four lenders, {lo:.0f}–{hi:.0f}× more common in the Charleston area",
            "Horizontal bar chart. $96,700-template loans per 1,000 one-person 2021 loans, Charleston tri-county vs "
            "the rest of SC and NC, for four online lenders and all other lenders combined. " +
            "; ".join(f"{d['lender']}: {d['a']:.1f} vs {d['b']:.1f}" for d in data) + ".")
    s.text(24, 32, f"Same four lenders, {lo:.0f}–{hi:.0f}× more common in the Charleston area", 20, weight="600")
    s.text(24, 56, "$96,700 loans per 1,000 one-person loans approved in 2021, by lender", 13, t["text2"])
    s.swatch(24, 84, t["accent"], "Charleston, Berkeley, Dorchester counties")
    s.swatch(310, 84, t["muted"], "Rest of South Carolina and North Carolina")
    pw = W - L - R
    xmax = 90
    base_y = T + rowh * len(data)
    for v in range(0, xmax + 1, 30):
        x = L + pw * v / xmax
        s.line(x, T - 6, x, base_y, t["grid"] if v else t["axis"])
        s.text(x, base_y + 16, f"{v}", 11, t["text2"], "middle")
    s.text(W - 24, 84, "Ratio", 12, t["text2"], "end", "600")
    for i, d in enumerate(data):
        y = T + i * rowh + 6
        name = d["lender"].replace(" SBF", "").replace(" Capital", "")
        name = "All other lenders" if name == "all other lenders" else name
        s.text(L - 12, y + barh + 5, name, 14, t["text"], "end", "500")
        s.hbar(L, y, pw * d["a"] / xmax, barh, t["accent"])
        s.text(L + pw * d["a"] / xmax + 6, y + barh - 3, f"{d['a']:.1f}", 12, t["text"], weight="600")
        s.hbar(L, y + barh + 3, pw * d["b"] / xmax, barh, t["muted"])
        s.text(L + pw * d["b"] / xmax + 6, y + 2 * barh, f"{d['b']:.1f}", 12, t["text2"])
        ratio = d["a"] / d["b"] if d["b"] else float("inf")
        s.text(W - 24, y + barh + 8, f"{ratio:.0f}×", 20 if i < len(data) - 1 else 16, t["text"], "end",
               "700" if i < len(data) - 1 else "500")
    s.text(L + pw / 2, base_y + 36, "$96,700 loans per 1,000", 12, t["text2"], "middle")
    return s


def weekly_data(rows, loans):
    ds = [datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date() for r in rows if r["LoanNumber"] in loans]
    monday = lambda d: d - datetime.timedelta(days=d.weekday())
    c = collections.Counter(map(monday, ds))
    w0, w1 = min(c), max(c)
    weeks = [w0 + datetime.timedelta(weeks=k) for k in range((w1 - w0).days // 7 + 1)]
    return weeks, [c.get(w, 0) for w in weeks], min(ds), max(ds)


def draw_weekly(t, weeks, ys, d0, d1):
    W, H, L, R, T, B = 760, 320, 56, 24, 84, 48
    peak = max(range(len(ys)), key=ys.__getitem__)
    s = Svg(W, H, t, "Approved in a burst",
            f"Column chart. Local $96,700-template loans by week approved, {d0:%b %d, %Y} to {d1:%b %d, %Y}. "
            + "; ".join(f"week of {w:%b %d}: {n}" for w, n in zip(weeks, ys)) + ".")
    s.text(24, 32, "Approved in a burst", 20, weight="600")
    s.text(24, 56, f"Local $96,700 loans by week approved: all {sum(ys)} between {d0:%b %-d} and {d1:%b %-d, %Y}",
           13, t["text2"])
    pw, ph, base = W - L - R, H - T - B, H - B
    ymax = max(10, ((max(ys) + 9) // 10) * 10)
    for v in range(0, ymax + 1, 10 if ymax <= 50 else 20):
        y = base - ph * v / ymax
        s.line(L, y, W - R, y, t["grid"] if v else t["axis"])
        s.text(L - 8, y + 4, f"{v}", 11, t["text2"], "end")
    step = pw / len(weeks)
    bw = min(24, step - 8)
    for i, (w, n) in enumerate(zip(weeks, ys)):
        x = L + i * step
        s.vbar(x + (step - bw) / 2, base, bw, ph * n / ymax, t["accent"])
        if w.day <= 7 or i == 0:
            s.text(x + step / 2, base + 18, f"{w:%b %-d}", 11, t["text2"], "middle")
    px, py = L + peak * step + step / 2, base - ph * ys[peak] / ymax
    s.text(px + bw / 2 + 8, py + 14, f"{ys[peak]} in one week", 15, t["text"], "start", "700")
    s.text(px + bw / 2 + 8, py + 33, f"(week of {weeks[peak]:%b %-d})", 13, t["text2"], "start")
    s.text(L + pw / 2, H - 8, "Week approved (weeks start on Monday)", 12, t["text2"], "middle")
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
    counts = bin_counts(rows)
    xs, ys, expected = spike_data(counts)
    ts, _ = templates(rows)
    t967 = next(t for t in ts if t["income"] == TEMPLATE)
    st = hero_stats(counts, t967, rows)
    weeks, wy, d0, d1 = weekly_data(rows, set(t967["loans"]))
    lend = lender_data()
    for mode, t in THEMES.items():
        draw_hero(t, counts, st).save(OUT / f"hero-{mode}.svg")
        draw_spike(t, xs, ys, expected).save(OUT / f"spike-{mode}.svg")
        draw_lenders(t, lend).save(OUT / f"lenders-{mode}.svg")
        draw_weekly(t, weeks, wy, d0, d1).save(OUT / f"weekly-{mode}.svg")
        draw_status(t).save(OUT / f"status-{mode}.svg")
    card = ROOT / "outputs" / "social-card.svg"
    card.parent.mkdir(exist_ok=True)
    draw_card(THEMES["dark"], counts, st).save(card)
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "1280", "-h", "640", str(card), "-o", str(card.with_suffix(".png"))],
                       check=True)
    print(f"Bins: {st['bins']:,} non-round ({st['shown']:,} up to $100,000 drawn; {st['hidden']:,} above, max "
          f"{st['hidden_max']}); $96,700 holds {st['n']}; runner-up {st['runner_up']}")
    print(f"${st['dollars']:,.0f} approved, {st['people']} borrowers; search-adjusted odds {st['p_fit']:.1e} fitted, "
          f"{st['p_fat']:.1e} with the tail fattened (size x0.75)")
    print(f"$96,700 bin: {ys[40]} loans; neighbour mean {expected:.2f}; detector n={t967['n']} exp={t967['expected']} p={t967['p']:.1e}")
    print(f"Weeks: {len(weeks)} ({d0} to {d1}); weekly counts {wy}")
    print(f"{'Lender':<20}{'Tri n':>8}{'Tri $96.7k':>11}{'per 1k':>8}{'Rest n':>9}{'Rest $96.7k':>12}{'per 1k':>8}")
    for d in lend:
        print(f"{d['lender']:<20}{d['tri_n']:>8,}{d['tri_t']:>11}{d['a']:>8.1f}{d['rest_n']:>9,}{d['rest_t']:>12}{d['b']:>8.2f}")
    print(f"Wrote 10 SVGs to {OUT.relative_to(ROOT)}/ and the link-preview card to outputs/")


if __name__ == "__main__":
    main()
