import { useState } from 'react';
import shared from '../../components/shared.module.css';
import { Toggle } from '../../components/Toggle';
import type { LenderRow, LendersData, Share } from '../../data/schema';
import { number } from '../../lib/format';
import { measured, timesMoreCommon, type Measure } from '../../lib/rates';
import css from './LenderComparison.module.css';

const OPTIONS = [
  { value: 'rate', label: 'Per 1,000 loans' },
  { value: 'count', label: 'Number of loans' },
] as const satisfies readonly { value: Measure; label: string }[];

const shortName = (name: string) =>
  name === 'all other lenders' ? 'All other lenders' : name.replace(/ (SBF|Capital)$/, '');

function Bar({ share, most, measure, here }: { share: Share; most: number; measure: Measure; here: boolean }) {
  const value = measured(share, measure);
  return (
    <span className={css.bar}>
      <i className={here ? css.here : undefined} style={{ width: `${(value / most) * 62}%` }} />
      <b>{measure === 'rate' ? value.toFixed(1) : number(value)}</b>
      <small>{number(share.template)} of {number(share.loans)}</small>
    </span>
  );
}

function Lender({ row, most, measure }: { row: LenderRow; most: number; measure: Measure }) {
  const times = timesMoreCommon(row);
  return (
    <li className={css.lender}>
      <h4>{shortName(row.name)}</h4>
      <span className={css.times}>{measure === 'rate' && times !== null && `${Math.round(times)}×`}</span>
      <Bar share={row.area} most={most} measure={measure} here />
      <Bar share={row.rest} most={most} measure={measure} here={false} />
    </li>
  );
}

export function LenderComparison({ data }: { data: LendersData }) {
  const [measure, setMeasure] = useState<Measure>('rate');
  const most = Math.max(...data.rows.flatMap((r) => [measured(r.area, measure), measured(r.rest, measure)]));
  const others = data.rows.find((r) => r.name === 'all other lenders');
  const matched = data.rows.filter((r) => r !== others).map((r) => Math.round(r.matchedRatio));

  return (
    <div data-testid="lenders">
      <Toggle label="Show" options={OPTIONS} value={measure} onChange={setMeasure} />
      <p className={css.key}><span className={css.keyHere}>Charleston, Berkeley and Dorchester counties</span><span>Rest of South Carolina and North Carolina</span></p>
      <ul className={css.lenders}>{data.rows.map((r) => <Lender key={r.name} row={r} most={most} measure={measure} />)}</ul>
      <p className={shared.note} aria-live="polite">
        {measure === 'rate'
          ? `$96,700 loans per 1,000 one-person loans approved in 2021. The right-hand number is how many times more common the figure is in the Charleston area. Matched on approval week, industry and first or second draw, the four lenders’ gaps are still ${Math.min(...matched)} to ${Math.max(...matched)} times, though outside the area each made only 4 to 9 such loans.`
          : others
            ? `Counts alone mislead, because lenders differ so much in size. All other lenders made ${others.rest.template} of these loans outside the area, but that’s out of ${number(others.rest.loans)}. Per 1,000 loans is the fair comparison.`
            : 'Counts alone mislead, because lenders differ so much in size.'}
      </p>
    </div>
  );
}
