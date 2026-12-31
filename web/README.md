# The interactive charts

React and TypeScript, drawn on [cwdes.com/ppp](https://cwdes.com/ppp). The analysis stays in Python; this only shows it.

```
SBA data → scripts/*.py (DuckDB) → scripts/export_web.py → public/data/*.json → schema check → React
```

| Folder | What's in it |
|---|---|
| `src/main.tsx` | Turns each `<div data-ppp="...">` on the page into a small React app |
| `src/data/` | The data contract (Zod schemas, which also give the types) and loading |
| `src/lib/` | Pure functions: the loan formula, rates, steps, formatting |
| `src/components/` | Shared pieces: the keyboard and pointer surface, the toggle, width measuring |
| `src/features/` | One folder per chart: `income`, `lenders`, `weeks`, `method` |
| `e2e/` | Browser tests |

## Decisions

| Decision | Why | Passed over |
|---|---|---|
| React only where there's interaction | The rest of the site is plain HTML and stays that way | Rebuilding the site in React |
| The static chart is replaced only after the data arrives and passes its checks | A failed download, a changed format or a crash leaves a working page | A spinner, then an error message |
| A separate React root per chart | They share no state, and one failing leaves the others | One app with portals |
| Statistics in Python, display in TypeScript | One source for each number, and it's the one the write-up uses | Recomputing in the browser |
| The loan formula exists twice, tied by `fixtures.json` | The calculator has to answer while someone types. Python writes the answers and TypeScript is tested against them | A server call per keystroke |
| The income chart has two fixed views and one switch | An earlier version had zoom, an overview strip, a search box and shortcuts. It buried the one thing it had to show: 194 against about 8 | Free exploration |
| "Every income" shows the busiest step in each $1,000 | 100 readable bars, where 4,000 steps would be thinner than a pixel. The label says what each bar is | Adding steps up, which would hide a single busy figure |
| The calculator stores only the box last typed in | The other is worked out on each render, so the two can't disagree | State for both, synced by an effect |
| Each chart is one slider to the keyboard | One tab stop, arrows to move, each reading spoken | A tab stop on every bar |
| Two panels in the weekly chart | $96,700 loans and all loans have very different scales | A second axis, which invites false comparisons |
| D3 for scales only | React already owns the page's elements | D3 drawing into the page itself |

## Privacy

The SBA's file is public and names borrowers, so a count of one can point at a person. Income steps holding 1 to 4
loans are exported as `null`, and neighbour averages are rounded, because unrounded ones would give the hidden counts
away by subtraction. There are no filters that combine lender, place and week: they would make small groups.

## Run it

```sh
npm install
npm run dev          # http://localhost:5173/assets/ppp/
npm test             # units and components
npm run e2e          # browser tests on the bare page; SITE=http://localhost:4321 runs them on the website
npm run to-site      # test, build, and copy into the website's repo
```

New data: `.venv/bin/python scripts/export_web.py` from the repo root. It stops if a figure no longer matches what
was published. `--check` compares without writing.
