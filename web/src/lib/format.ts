const whole = new Intl.NumberFormat('en-US');
const cents = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const number = (n: number) => whole.format(n);
export const dollars = (n: number) => `$${whole.format(Math.round(n))}`;
export const dollarsAndCents = (n: number) => `$${cents.format(n)}`;
export const loans = (n: number) => `${whole.format(n)} ${n === 1 ? 'loan' : 'loans'}`;

/** "2021-04-26" to "Apr 26". Read as UTC, or the day slips back one west of Greenwich. */
export const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });

/** What someone typed into a money box: "$96,700" is 96700, and nonsense is null. */
export function readMoney(text: string): number | null {
  const clean = text.replace(/[$,\s]/g, '');
  return /^\d+(\.\d*)?$/.test(clean) ? Number(clean) : null;
}
