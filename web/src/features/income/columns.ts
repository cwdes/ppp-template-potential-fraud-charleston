import { dollars, loans } from '../../lib/format';
import { tallest, type Step } from '../../lib/steps';

export type View = 'near' | 'all';

/** One bar of the chart: a single $25 step up close, or the busiest step in each $1,000 across every income. */
export interface Column { step: Step; title: string; detail: string }

const EITHER_SIDE = 12;      // steps shown each side of the figure: $300
const STEPS_PER_COLUMN = 40; // $1,000

const count = (s: Step) => (s.loans === null ? '1 to 4 loans' : loans(s.loans));

function detailUpClose(s: Step): string {
  if (s.mostlyFiltered) return 'mostly round figures, which are left out';
  const times = s.loans && s.neighbours ? s.loans / s.neighbours : 0;
  return times >= 10 ? `${Math.round(times)} times the nearby average of ${s.neighbours}` : `nearby figures average ${s.neighbours}`;
}

export function toColumns(steps: Step[], home: number, view: View): Column[] {
  if (view === 'near') {
    return steps.slice(home - EITHER_SIDE, home + EITHER_SIDE + 1)
      .map((step) => ({ step, title: `${dollars(step.income)}: ${count(step)}`, detail: detailUpClose(step) }));
  }
  const columns: Column[] = [];
  for (let i = 0; i + STEPS_PER_COLUMN <= steps.length; i += STEPS_PER_COLUMN) {
    const group = steps.slice(i, i + STEPS_PER_COLUMN);
    const step = group.reduce((best, s) => (tallest(s) * +(s.loans !== 0) > tallest(best) * +(best.loans !== 0) ? s : best));
    const from = group[0]!.income;
    columns.push({ step, title: `${dollars(step.income)}: ${count(step)}`, detail: `the busiest figure from ${dollars(from)} to ${dollars(from + 1000)}` });
  }
  return columns;
}
