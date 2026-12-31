import type { KeyboardEvent, PointerEvent, ReactNode } from 'react';
import css from './Plot.module.css';

interface PlotProps {
  width: number;
  height: number;
  /** Which bar is under this x, in pixels from the left of the plot. */
  indexAt: (x: number) => number;
  selected: number;
  count: number;
  label: string;
  /** What a screen reader says for the chosen bar. */
  valueText: string;
  pageSize?: number;
  onMove: (by: number) => void;
  onSelect: (index: number) => void;
  onHover: (index: number | null) => void;
  children: ReactNode;
}

/*
  A row of bars you can point at, tap, or step along with the arrow keys. It behaves as a slider: one tab stop,
  arrows for the next bar, and the reading spoken on each step. That beats a tab stop on every bar.
*/
export function Plot({ width, height, indexAt, selected, count, label, valueText, pageSize = 10, onMove, onSelect, onHover, children }: PlotProps) {
  const at = (e: PointerEvent<SVGSVGElement>) => indexAt(e.clientX - e.currentTarget.getBoundingClientRect().left);

  function onKeyDown(e: KeyboardEvent) {
    const by = {
      ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1,
      PageUp: pageSize, PageDown: -pageSize, Home: -count, End: count,
    }[e.key];
    if (by === undefined || e.metaKey || e.ctrlKey || e.altKey) return;
    e.preventDefault(); // or the page scrolls too
    onHover(null);
    onMove(by);
  }

  return (
    <svg
      className={css.plot} width={width} height={height} viewBox={`0 0 ${width} ${height}`}
      role="slider" tabIndex={0} aria-label={label} aria-orientation="horizontal"
      aria-valuemin={0} aria-valuemax={count - 1} aria-valuenow={selected} aria-valuetext={valueText}
      onKeyDown={onKeyDown}
      onPointerMove={(e) => onHover(at(e))}
      onPointerLeave={() => onHover(null)}
      onPointerCancel={() => onHover(null)}
      onClick={(e) => onSelect(indexAt(e.clientX - e.currentTarget.getBoundingClientRect().left))}
    >
      {children}
    </svg>
  );
}
