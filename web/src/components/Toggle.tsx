import css from './Toggle.module.css';

interface ToggleProps<T extends string> {
  label: string;
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
}

/** Two or three choices in a row. T ties the value to the options, so a misspelt choice won't compile. */
export function Toggle<T extends string>({ label, options, value, onChange }: ToggleProps<T>) {
  return (
    <div className={css.toggle} role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => onChange(o.value)}>{o.label}</button>
      ))}
    </div>
  );
}
