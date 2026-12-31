import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it } from 'vitest';
import incomeJson from '../../public/data/income.json';
import lendersJson from '../../public/data/lenders.json';
import weeksJson from '../../public/data/weeks.json';
import { IncomeSchema, LendersSchema, WeeksSchema } from '../data/schema';
import { IncomeExplorer } from './income/IncomeExplorer';
import { LenderComparison } from './lenders/LenderComparison';
import { LoanCalculator } from './method/LoanCalculator';
import { WeeklyChart } from './weeks/WeeklyChart';

const income = IncomeSchema.parse(incomeJson);
afterEach(cleanup);

it('IncomeExplorer opens on the finding, steps along, and goes back to it when the view changes', async () => {
  const user = userEvent.setup();
  render(<IncomeExplorer data={income} />);
  const slider = screen.getByRole('slider');
  expect(slider.getAttribute('aria-valuetext')).toBe('$96,700: 194 loans, 24 times the nearby average of 8');
  slider.focus();
  await user.keyboard('{ArrowRight}');
  expect(slider.getAttribute('aria-valuetext')).toContain('$96,725');
  await user.click(screen.getByRole('button', { name: 'Every income' }));
  expect(slider.getAttribute('aria-valuetext')).toBe('$96,700: 194 loans, the busiest figure from $96,000 to $97,000');
  expect(screen.getByText('No other figure passes 31')).toBeTruthy();
});

it('LenderComparison switches between rates and counts', async () => {
  const user = userEvent.setup();
  render(<LenderComparison data={LendersSchema.parse(lendersJson)} />);
  const first = screen.getAllByRole('listitem')[0]!;
  expect(within(first).getByText('80.0')).toBeTruthy();
  expect(within(first).getByText('156×')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Number of loans' }));
  expect(within(first).getByText('75')).toBeTruthy();
  expect(within(first).queryByText('156×')).toBeNull();
  expect(screen.getByText(/Counts alone mislead/)).toBeTruthy();
});

it('WeeklyChart opens on the busiest week and steps to the next', async () => {
  const user = userEvent.setup();
  render(<WeeklyChart data={WeeksSchema.parse(weeksJson)} />);
  const slider = screen.getByRole('slider');
  expect(slider.getAttribute('aria-valuetext')).toBe('Week of Apr 26: 67 loans at $96,700, out of 3,542, or 18.9 per 1,000');
  slider.focus();
  await user.keyboard('{ArrowRight}');
  expect(slider.getAttribute('aria-valuetext')).toContain('Week of May 3: 2 loans');
});

it('LoanCalculator works both ways and explains the figure', async () => {
  const user = userEvent.setup();
  render(<LoanCalculator data={income} />);
  const annual = screen.getByLabelText<HTMLInputElement>('Annual income'), loan = screen.getByLabelText<HTMLInputElement>('Loan amount');
  expect(loan.value).toBe('20,146');
  expect(screen.getByText(/194 loans imply/)).toBeTruthy();
  await user.selectOptions(screen.getByLabelText('Kind of loan'), 'secondFood');
  expect(loan.value).toBe('28,204');
  await user.clear(loan);
  expect(annual.value).toBe('');
  await user.type(loan, '20146');
  await user.selectOptions(screen.getByLabelText('Kind of loan'), 'first');
  expect(annual.value).toBe('96,701');
  await user.clear(annual);
  await user.type(annual, '52000');
  expect(screen.getByText(/about \$52,000 a year/)).toBeTruthy();
});
