import { expect, it } from 'vitest';
import json from '../../../public/data/income.json';
import { IncomeSchema } from '../../data/schema';
import { indexOf, toSteps } from '../../lib/steps';
import { toColumns } from './columns';

const data = IncomeSchema.parse(json);
const steps = toSteps(data), home = indexOf(96700, data);

it('puts the figure in the middle up close', () => {
  const near = toColumns(steps, home, 'near');
  expect(near.map((c) => c.step.income)).toEqual(Array.from({ length: 25 }, (_, i) => 96400 + i * 25));
  expect(near[12]).toMatchObject({ title: '$96,700: 194 loans', detail: '24 times the nearby average of 8' });
});
it('takes the busiest figure in each $1,000 across every income', () => {
  const all = toColumns(steps, home, 'all');
  expect(all).toHaveLength(100);
  all.forEach((c, i) => {
    const group = steps.slice(i * 40, i * 40 + 40);
    expect(c.step.loans ?? 4).toBe(Math.max(...group.map((s) => s.loans ?? 4)));
  });
  expect(all[96]!.step.income).toBe(96700);
  expect(Math.max(...all.filter((_, i) => i !== 96).map((c) => c.step.loans ?? 4))).toBe(31);
});
