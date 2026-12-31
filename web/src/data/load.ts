import { IncomeSchema, LendersSchema, WeeksSchema } from './schema';

interface Parser<T> { parse(value: unknown): T }

async function load<T>(file: string, schema: Parser<T>): Promise<T> {
  const response = await fetch(`${import.meta.env.BASE_URL}data/${file}`);
  if (!response.ok) throw new Error(`${file}: ${response.status}`);
  return schema.parse(await response.json());
}

/** Runs `make` once and hands the same promise to everyone who asks. */
function once<T>(make: () => Promise<T>): () => Promise<T> {
  let kept: Promise<T> | undefined;
  return () => (kept ??= make());
}

export const loadIncome = once(() => load('income.json', IncomeSchema)); // the explorer and the calculator share it
export const loadLenders = once(() => load('lenders.json', LendersSchema));
export const loadWeeks = once(() => load('weeks.json', WeeksSchema));
