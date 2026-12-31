/*
  The PPP loan formula and the round-figure filter, copied from scripts/ppp_templates.py so the calculator can
  run in the browser. formula.test.ts holds these to fixtures.json, which the Python writes.
*/
export type Draw = 'first' | 'second' | 'secondFood';

export const MONTHS: Record<Draw, number> = { first: 2.5, second: 2.5, secondFood: 3.5 };
export const MOST_INCOME = 100_000; // one person's pay counted up to here

export const loanFor = (income: number, draw: Draw) => (Math.min(income, MOST_INCOME) / 12) * MONTHS[draw];
export const incomeFor = (loan: number, draw: Draw) => (loan * 12) / MONTHS[draw];

const TOLERANCE = 10; // dollars a year, since loan amounts are often rounded to the dollar
// the figures people round to, as a year's pay; the order is the order they are explained in
const BASES = [
  { yearly: 250, say: (income: number) => `about $${nearest(income, 250).toLocaleString('en-US')} a year` },
  { yearly: 2080, say: (income: number) => `about $${nearest(income, 2080) / 2080} an hour, full time` },
  { yearly: 520, say: (income: number) => `about $${nearest(income, 520) / 52} a week` },
  { yearly: 260, say: (income: number) => `about $${nearest(income, 260) / 26} every two weeks` },
  { yearly: 120, say: (income: number) => `about $${nearest(income, 120) / 12} a month` },
  { yearly: 240, say: (income: number) => `about $${nearest(income, 240) / 24} twice a month` },
];

function nearest(income: number, base: number) {
  return Math.round(income / base) * base;
}

/** The round figure an income sits on, in words, or null if it isn't round. */
export function roundFigure(income: number): string | null {
  const base = BASES.find(({ yearly }) => Math.abs(income - nearest(income, yearly)) <= TOLERANCE);
  return base ? base.say(income) : null;
}
