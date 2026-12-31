import type { LenderRow, Share, WeekRow } from '../data/schema';

export type Measure = 'rate' | 'count';

export const perThousand = ({ loans, template }: Pick<Share, 'loans' | 'template'>) =>
  loans === 0 ? 0 : (1000 * template) / loans;

export const measured = (share: Pick<Share, 'loans' | 'template'>, measure: Measure) =>
  measure === 'rate' ? perThousand(share) : share.template;

/** How many times more common the figure is in the Charleston area; null when the rest has none to compare. */
export function timesMoreCommon(row: Pick<LenderRow, 'area' | 'rest'>): number | null {
  const rest = perThousand(row.rest);
  return rest === 0 ? null : perThousand(row.area) / rest;
}

export function peakWeek(rows: WeekRow[], measure: Measure): number {
  return rows.reduce((best, row, i) => (measured(row, measure) > measured(rows[best]!, measure) ? i : best), 0);
}
