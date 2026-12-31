import * as z from 'zod/mini';

/*
  The contract with scripts/export_web.py. Each schema checks the JSON when it arrives and also gives the
  TypeScript type, so the two can't drift apart. `schema` is the version: a file with another number fails
  here, and the page keeps its static chart.
*/
const count = z.number().check(z.int(), z.nonnegative());
const head = { schema: z.literal(1), asOf: z.string(), population: z.string() };

export const IncomeSchema = z.object({
  ...head,
  step: z.number().check(z.positive()),
  first: z.number(),
  template: z.number(),
  hiddenBelow: count,
  /** Loans in each step; null means 1 to 4, kept back because the source data names people. */
  counts: z.array(z.nullable(count)).check(z.minLength(1)),
  /** Average of the 76 steps around each one; null close to the $100,000 cap. */
  neighbours: z.array(z.nullable(z.number())),
  mostlyFiltered: z.array(z.number()),
  summary: z.object({
    loans: count, borrowers: count, dollars: count, stepsWithLoans: count, nextBusiest: count,
  }),
}).check(z.refine((d) => d.counts.length === d.neighbours.length, 'counts and neighbours differ in length'));

const share = z.object({ loans: count.check(z.positive()), template: count })
  .check(z.refine((s) => s.template <= s.loans, 'more $96,700 loans than loans'));

export const LendersSchema = z.object({
  ...head,
  rows: z.array(z.object({ name: z.string(), area: share, rest: share, matchedRatio: z.number() })).check(z.minLength(1)),
});

export const WeeksSchema = z.object({
  ...head,
  firstApproved: z.string(),
  lastApproved: z.string(),
  rows: z.array(z.object({ week: z.string(), loans: count, template: count })).check(z.minLength(1)),
});

export type IncomeData = z.infer<typeof IncomeSchema>;
export type LendersData = z.infer<typeof LendersSchema>;
export type LenderRow = LendersData['rows'][number];
export type Share = LenderRow['area'];
export type WeeksData = z.infer<typeof WeeksSchema>;
export type WeekRow = WeeksData['rows'][number];
