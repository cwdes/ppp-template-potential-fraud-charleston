import { useState } from 'react';
import type { IncomeData } from '../../data/schema';
import { dollars, dollarsAndCents, readMoney } from '../../lib/format';
import { incomeFor, loanFor, MONTHS, MOST_INCOME, roundFigure, type Draw } from '../../lib/formula';
import { indexOf, toSteps } from '../../lib/steps';
import css from './LoanCalculator.module.css';

const DRAWS: { value: Draw; label: string }[] = [
  { value: 'first', label: 'First loan (2.5 months)' },
  { value: 'second', label: 'Second loan (2.5 months)' },
  { value: 'secondFood', label: 'Second loan, food or lodging (3.5 months)' },
];

/*
  Two boxes, one fact. Only what was typed is stored (which box, and its text); the other box is worked out on
  every render. Storing both would leave two copies to keep in step.
*/
type Typed = { box: 'income' | 'loan'; text: string };

export function LoanCalculator({ data }: { data: IncomeData }) {
  const [draw, setDraw] = useState<Draw>('first');
  const [typed, setTyped] = useState<Typed>({ box: 'income', text: '96,700' });

  const amount = readMoney(typed.text);
  const income = amount === null ? null : typed.box === 'income' ? amount : incomeFor(amount, draw);
  const loan = amount === null ? null : typed.box === 'loan' ? amount : loanFor(amount, draw);
  const boxText = (box: Typed['box'], value: number | null) =>
    typed.box === box ? typed.text : value === null ? '' : Math.round(value).toLocaleString('en-US');

  return (
    <div data-testid="calculator">
      <div className={css.fields}>
        <label>Annual income
          <input inputMode="decimal" autoComplete="off" value={boxText('income', income)} onChange={(e) => setTyped({ box: 'income', text: e.target.value })} />
        </label>
        <label>Loan amount
          <input inputMode="decimal" autoComplete="off" value={boxText('loan', loan)} onChange={(e) => setTyped({ box: 'loan', text: e.target.value })} />
        </label>
        <label className={css.wide}>Kind of loan
          <select value={draw} onChange={(e) => setDraw(e.target.value as Draw)}>
            {DRAWS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
          </select>
        </label>
      </div>
      <div className={css.result} aria-live="polite">
        {income === null || loan === null ? <p>Type a dollar amount, such as 52,000.</p> : <Result {...{ data, income, loan, draw }} fromLoan={typed.box === 'loan'} />}
      </div>
    </div>
  );
}

function Result({ data, income, loan, draw, fromLoan }: { data: IncomeData; income: number; loan: number; draw: Draw; fromLoan: boolean }) {
  const months = MONTHS[draw];
  const over = income > MOST_INCOME + 12; // a loan at the cap, rounded up to the dollar, is still at the cap
  const sum = fromLoan
    ? `${dollarsAndCents(loan)} ÷ ${months} × 12 = ${dollars(income)} a year`
    : `${dollars(Math.min(income, MOST_INCOME))} ÷ 12 × ${months} = ${dollarsAndCents(loan)}`;
  return (
    <>
      <p><strong>{sum}</strong></p>
      <p>{verdict(data, income, over, fromLoan)}</p>
    </>
  );
}

function verdict(data: IncomeData, income: number, over: boolean, fromLoan: boolean): string {
  if (over) return fromLoan
    ? 'That’s more than one person could borrow, so it would include other employees’ pay.'
    : 'One person’s pay counted only up to $100,000, so any income above that gives the same loan.';
  if (income >= 99_800) return 'This is at the $100,000 cap, where many loans meet, so the method leaves it out.';
  const round = roundFigure(income);
  if (round) return `That’s ${round}. People round when they estimate, so the method leaves it out.`;
  const step = toSteps(data)[indexOf(income, data)]!;
  const here = step.loans === null ? '1 to 4 loans imply' : step.loans === 0 ? 'No loans imply' : `${step.loans} loans imply`;
  return `Not a round figure, so it counts. ${here} an income in this $25 step; nearby steps average ${step.neighbours}.`;
}
