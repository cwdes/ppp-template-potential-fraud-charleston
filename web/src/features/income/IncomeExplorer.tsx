import { scaleLinear } from 'd3-scale';
import { useMemo, useState } from 'react';
import { Plot } from '../../components/Plot';
import shared from '../../components/shared.module.css';
import { Toggle } from '../../components/Toggle';
import { useWidth } from '../../components/useWidth';
import type { IncomeData } from '../../data/schema';
import { dollars } from '../../lib/format';
import { clamp, indexOf, tallest, toSteps } from '../../lib/steps';
import { toColumns, type View } from './columns';

const OPTIONS = [
  { value: 'near', label: 'Up close' },
  { value: 'all', label: 'Every income' },
] as const satisfies readonly { value: View; label: string }[];

const HEIGHT = 250, TOP = 12, BASE = 222, LEFT = 34;

export function IncomeExplorer({ data }: { data: IncomeData }) {
  const [view, setView] = useState<View>('near');
  // null means the figure itself, which sits at a different place in each view
  const [chosen, setChosen] = useState<number | null>(null);
  const [hovered, setHovered] = useState<number | null>(null);
  const [box, width] = useWidth<HTMLDivElement>();

  // worked out from the data and the view, so not stored
  const columns = useMemo(() => toColumns(toSteps(data), indexOf(data.template, data), view), [data, view]);
  const home = columns.findIndex((c) => c.step.income === data.template);
  const selected = chosen ?? home;
  const active = hovered ?? selected;
  const { title, detail } = columns[active]!;
  const spoken = columns[selected]!;

  const slot = (width - LEFT) / columns.length;
  const bar = Math.min(24, slot - (slot > 8 ? 3 : 1));
  const middle = (i: number) => LEFT + (i + 0.5) * slot;
  const y = scaleLinear([0, 200], [BASE, TOP]); // the same in both views, so they compare

  function change(next: View) {
    setView(next);
    setChosen(null);
    setHovered(null);
  }

  return (
    <div ref={box} data-testid="income">
      <Toggle label="Show" options={OPTIONS} value={view} onChange={change} />
      <p className={shared.reading}><strong>{title}</strong><span>{detail}</span></p>
      <Plot
        width={width} height={HEIGHT} selected={selected} count={columns.length}
        label="Loans by implied income. Use the arrow keys to move one bar." valueText={`${spoken.title}, ${spoken.detail}`}
        indexAt={(px) => clamp(Math.floor((px - LEFT) / slot), 0, columns.length - 1)}
        onMove={(by) => setChosen(clamp(selected + by, 0, columns.length - 1))} onSelect={setChosen} onHover={setHovered}
      >
        {[0, 50, 100, 150, 200].map((t) => (
          <g key={t}>
            <line x1={LEFT} x2={width} y1={y(t)} y2={y(t)} className={t ? shared.grid : shared.axis} />
            <text x={LEFT - 7} y={y(t) + 4} textAnchor="end">{t}</text>
          </g>
        ))}
        <rect x={LEFT + active * slot} y={TOP} width={slot} height={BASE - TOP} fill="var(--line)" opacity={0.08} />
        {columns.map(({ step }, i) => step.loans !== 0 && (
          <rect
            key={step.income} data-income={step.income} x={middle(i) - bar / 2} width={bar}
            y={y(tallest(step))} height={BASE - y(tallest(step))} rx={bar > 6 ? 1.5 : 0}
            className={i === home ? shared.peak : i === active ? shared.on : step.loans === null ? shared.hidden : shared.bar}
          />
        ))}
        {view === 'near' ? (
          <>
            <text x={LEFT} y={HEIGHT - 8}>{dollars(columns[0]!.step.income)}</text>
            <text x={middle(home)} y={HEIGHT - 8} textAnchor="middle">{dollars(data.template)}</text>
            <text x={width} y={HEIGHT - 8} textAnchor="end">{dollars(columns[columns.length - 1]!.step.income)}</text>
          </>
        ) : (
          <>
            <text x={LEFT + 4} y={y(56)}>No other figure passes {data.summary.nextBusiest}</text>
            <text x={LEFT} y={HEIGHT - 8}>$0</text>
            <text x={LEFT + (width - LEFT) / 2} y={HEIGHT - 8} textAnchor="middle">$50,000</text>
            <text x={width} y={HEIGHT - 8} textAnchor="end">$100,000</text>
          </>
        )}
      </Plot>
      <p className={shared.note}>
        {view === 'near'
          ? 'Loans by the annual income their amounts imply, in $25 steps. The palest bars hold 1 to 4 loans; the SBA’s data names borrowers, so the exact number is left out.'
          : 'The busiest $25 step in every $1,000 of income, with round incomes left out.'}
      </p>
    </div>
  );
}
