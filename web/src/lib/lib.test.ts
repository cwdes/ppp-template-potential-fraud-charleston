import { describe, expect, it } from 'vitest';
import income from '../../public/data/income.json';
import lenders from '../../public/data/lenders.json';
import weeks from '../../public/data/weeks.json';
import { IncomeSchema, LendersSchema, WeeksSchema } from '../data/schema';
import fixtures from './fixtures.json';
import { day, readMoney } from './format';
import { incomeFor, loanFor, roundFigure, type Draw } from './formula';
import { peakWeek, perThousand, timesMoreCommon } from './rates';
import { busiest, indexOf, toSteps } from './steps';

describe('the formula agrees with the Python', () => {
  it.each(fixtures.formula)('$draw loan of $amount', ({ draw, amount, income }) => {
    expect(incomeFor(amount, draw as Draw)).toBeCloseTo(income, 5);
  });
  it.each(fixtures.round)('$income is round: $round', ({ income, round }) => {
    expect(roundFigure(income) !== null).toBe(round);
  });
  it('gives the two loan amounts in the write-up', () => {
    expect(Math.ceil(loanFor(96700, 'first'))).toBe(20146);
    expect(Math.round(loanFor(96700, 'secondFood'))).toBe(28204);
  });
  it('stops counting pay at $100,000', () => {
    expect(loanFor(250000, 'first')).toBe(loanFor(100000, 'first'));
  });
});

describe('the exported data', () => {
  it('passes its own checks', () => {
    for (const [schema, data] of [[IncomeSchema, income], [LendersSchema, lenders], [WeeksSchema, weeks]] as const) {
      expect(schema.safeParse(data).success).toBe(true);
    }
  });
  it('is refused in a shape or version the page does not know', () => {
    expect(IncomeSchema.safeParse({ ...income, schema: 2 }).success).toBe(false);
    expect(IncomeSchema.safeParse({ ...income, neighbours: [] }).success).toBe(false);
    expect(WeeksSchema.safeParse({ ...weeks, rows: [] }).success).toBe(false);
  });
  it('never gives a count of 1 to 4', () => {
    expect(income.counts.filter((n) => n !== null && n > 0 && n < 5)).toEqual([]);
  });
  it('matches the published figures', () => {
    const steps = toSteps(IncomeSchema.parse(income));
    expect(busiest(steps, 2).map((s) => [s.income, s.loans])).toEqual([[96700, 194], [98775, 31]]);
    expect(weeks.rows.reduce((n, r) => n + r.template, 0)).toBe(194);
    expect(weeks.rows[peakWeek(weeks.rows, 'count')]).toMatchObject({ week: '2021-04-26', template: 67 });
    expect(lenders.rows.map((r) => Math.round(timesMoreCommon(r)!))).toEqual([156, 61, 65, 41, 1]);
  });
});

describe('small helpers', () => {
  it('finds the step for an income, inside the chart', () => {
    const d = { first: 0, step: 25, counts: income.counts };
    expect([96700, 96700.8, 96712.4, 1e9, -5].map((n) => indexOf(n, d))).toEqual([3868, 3868, 3868, 4000, 0]);
    expect([12.5, 37.5].map((n) => indexOf(n, d))).toEqual([0, 2]); // halves go to even, like Python
  });
  it('divides by nothing safely', () => {
    expect(perThousand({ loans: 0, template: 0 })).toBe(0);
    expect(timesMoreCommon({ area: { loans: 10, template: 1 }, rest: { loans: 10, template: 0 } })).toBeNull();
  });
  it('reads money as people type it', () => {
    expect(['$96,700', ' 52000 ', '20145.83', '', 'abc', '-5', '1.2.3'].map(readMoney)).toEqual([96700, 52000, 20145.83, null, null, null, null]);
  });
  it('does not slip a day west of Greenwich', () => expect(day('2021-04-26')).toBe('Apr 26'));
});
