import type { IncomeData } from '../data/schema';

/** One $25 step of the income chart, with everything a reader can be told about it. */
export interface Step {
  index: number;
  income: number;
  /** null: 1 to 4 loans, not given exactly */
  loans: number | null;
  neighbours: number | null;
  mostlyFiltered: boolean;
}

export function toSteps(data: IncomeData): Step[] {
  const filtered = new Set(data.mostlyFiltered);
  return data.counts.map((loans, index) => {
    const income = data.first + index * data.step;
    return { index, income, loans, neighbours: data.neighbours[index] ?? null, mostlyFiltered: filtered.has(income) };
  });
}

/** The step an income falls in, kept inside the chart. Halves go to the even step, as Python's round() does. */
export function indexOf(income: number, data: Pick<IncomeData, 'first' | 'step' | 'counts'>): number {
  const exact = (income - data.first) / data.step;
  const down = Math.floor(exact);
  const index = exact - down === 0.5 ? down + (down % 2) : Math.round(exact);
  return clamp(index, 0, data.counts.length - 1);
}

export const clamp = (n: number, low: number, high: number) => Math.min(Math.max(n, low), high);

export const busiest = (steps: Step[], n: number) =>
  steps.filter((s) => s.loans !== null).sort((a, b) => b.loans! - a.loans! || b.income - a.income).slice(0, n);

/** The tallest a step could be: a hidden count is at most 4. */
export const tallest = (step: Step) => step.loans ?? 4;
