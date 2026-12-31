import { StrictMode, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { loadIncome, loadLenders, loadWeeks } from './data/load';
import { IncomeExplorer } from './features/income/IncomeExplorer';
import { LenderComparison } from './features/lenders/LenderComparison';
import { LoanCalculator } from './features/method/LoanCalculator';
import { WeeklyChart } from './features/weeks/WeeklyChart';

/*
  The page is plain HTML with a static chart in each <div data-ppp="...">. Each one becomes a small React app of
  its own once its data has arrived and passed its checks. Until then, or if anything fails, the static chart stays.
*/
const PARTS: Record<string, () => Promise<ReactNode>> = {
  income: async () => <IncomeExplorer data={await loadIncome()} />,
  lenders: async () => <LenderComparison data={await loadLenders()} />,
  weeks: async () => <WeeklyChart data={await loadWeeks()} />,
  calculator: async () => <LoanCalculator data={await loadIncome()} />,
};

async function mount(slot: HTMLElement) {
  const part = PARTS[slot.dataset.ppp ?? ''];
  if (!part || slot.dataset.ready) return;
  slot.dataset.ready = 'loading';
  const still = [...slot.childNodes];
  try {
    const content = await part();
    const root = createRoot(slot, {
      onUncaughtError(error) { // a crash while drawing puts the static chart back
        console.error(error);
        queueMicrotask(() => { root.unmount(); slot.replaceChildren(...still); slot.dataset.ready = 'failed'; });
      },
    });
    root.render(<StrictMode>{content}</StrictMode>);
    slot.dataset.ready = 'yes';
  } catch (error) {
    console.error(error);
    slot.dataset.ready = 'failed';
  }
}

document.querySelectorAll<HTMLElement>('[data-ppp]').forEach((slot) => void mount(slot));
