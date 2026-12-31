import { scaleLinear } from 'd3-scale';
import { useState } from 'react';
import { Plot } from '../../components/Plot';
import shared from '../../components/shared.module.css';
import { Toggle } from '../../components/Toggle';
import { useWidth } from '../../components/useWidth';
import type { WeekRow, WeeksData } from '../../data/schema';
import { day, loans, number } from '../../lib/format';
import { measured, peakWeek, perThousand, type Measure } from '../../lib/rates';
import { clamp } from '../../lib/steps';
import { EVENTS } from './events';
import css from './WeeklyChart.module.css';

const OPTIONS = [
  { value: 'count', label: 'Number of loans' },
  { value: 'rate', label: 'Per 1,000 loans' },
] as const satisfies readonly { value: Measure; label: string }[];

const LEFT = 48, HEIGHT = 330;
const UPPER = { top: 40, base: 190 }, LOWER = { top: 232, base: 300 };
const WEEK = 7 * 86_400_000;

/** Two charts on one set of weeks. The scales differ, so they get a panel each and never share an axis. */
export function WeeklyChart({ data }: { data: WeeksData }) {
  const { rows } = data;
  const [measure, setMeasure] = useState<Measure>('count');
  const [selected, setSelected] = useState(() => peakWeek(rows, 'count'));
  const [hovered, setHovered] = useState<number | null>(null);
  const [box, width] = useWidth<HTMLDivElement>();

  const active = hovered ?? selected;
  const slot = (width - LEFT) / rows.length;
  const bar = Math.min(24, slot - 3);
  const x = (i: number) => LEFT + i * slot;
  const upper = scaleLinear([0, Math.max(...rows.map((r) => measured(r, measure)))], [UPPER.base, UPPER.top]).nice(3);
  const lower = scaleLinear([0, Math.max(...rows.map((r) => r.loans))], [LOWER.base, LOWER.top]).nice(2);
  const say = (r: WeekRow) =>
    `Week of ${day(r.week)}: ${loans(r.template)} at $96,700, out of ${number(r.loans)}, or ${perThousand(r).toFixed(1)} per 1,000`;
  const start = Date.parse(rows[0]!.week);
  const row = rows[active]!;

  return (
    <div ref={box} data-testid="weeks">
      <Toggle label="Show" options={OPTIONS} value={measure} onChange={setMeasure} />
      <p className={shared.reading}>
        <strong>Week of {day(row.week)}: {loans(row.template)} at $96,700</strong>
        <span>out of {number(row.loans)} approved in all, or {perThousand(row).toFixed(1)} per 1,000</span>
      </p>
      <Plot
        width={width} height={HEIGHT} selected={selected} count={rows.length} pageSize={4}
        label="Loans by week approved. Use the arrow keys to move one week." valueText={say(rows[selected]!)}
        indexAt={(px) => clamp(Math.floor((px - LEFT) / slot), 0, rows.length - 1)}
        onMove={(by) => setSelected((i) => clamp(i + by, 0, rows.length - 1))} onSelect={setSelected} onHover={setHovered}
      >
        <rect x={x(active)} y={UPPER.top - 8} width={slot} height={LOWER.base - UPPER.top + 8} fill="var(--line)" opacity={0.08} />
        <text x={0} y={12} className={css.title}>{measure === 'count' ? '$96,700 loans' : '$96,700 loans per 1,000'}</text>
        <text x={0} y={LOWER.top - 14} className={css.title}>All PPP loans</text>
        {[{ scale: upper, n: 3 }, { scale: lower, n: 2 }].map(({ scale, n }, panel) => scale.ticks(n).map((t) => (
          <g key={`${panel}-${t}`}>
            <line x1={LEFT} x2={width} y1={scale(t)} y2={scale(t)} className={t ? shared.grid : shared.axis} />
            <text x={LEFT - 7} y={scale(t) + 4} textAnchor="end">{number(t)}</text>
          </g>
        )))}
        {rows.map((r, i) => (
          <g key={r.week}>
            <rect x={x(i) + (slot - bar) / 2} width={bar} y={upper(measured(r, measure))} height={UPPER.base - upper(measured(r, measure))} rx={1.5} className={shared.peak} />
            <rect x={x(i) + (slot - bar) / 2} width={bar} y={lower(r.loans)} height={LOWER.base - lower(r.loans)} rx={1.5} className={i === active ? shared.on : shared.bar} />
          </g>
        ))}
        {EVENTS.map((e, i) => {
          const at = LEFT + ((Date.parse(e.date) - start) / WEEK) * slot;
          return (
            <g key={e.date}>
              <line x1={at} x2={at} y1={UPPER.top - 10} y2={LOWER.base} className={css.event} />
              <circle cx={at} cy={UPPER.top - 14} r={9} className={css.badge} />
              <text x={at} y={UPPER.top - 9.5} textAnchor="middle" className={css.number}>{i + 1}</text>
            </g>
          );
        })}
        <text x={LEFT} y={HEIGHT - 8}>{day(rows[0]!.week)}</text>
        <text x={width} y={HEIGHT - 8} textAnchor="end">{day(rows[rows.length - 1]!.week)}</text>
      </Plot>
      <ol className={css.events}>
        {EVENTS.map((e, i) => (
          <li key={e.date}><b>{i + 1}. {day(e.date)}</b> {e.text} <a href={e.source}>{e.from}</a></li>
        ))}
      </ol>
      <p className={shared.note}>
        By week approved, 2021, in Charleston, Berkeley and Dorchester counties and Mecklenburg County, NC. The two dates
        are for context: loans rising or falling after a rule change doesn’t show the change caused it.
      </p>
    </div>
  );
}
