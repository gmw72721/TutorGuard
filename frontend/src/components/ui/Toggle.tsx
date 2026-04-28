import * as React from "react";
import { cn } from "../../lib/utils";

export interface ToggleProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
  id: string;
}

const Toggle = React.forwardRef<HTMLInputElement, ToggleProps>(
  ({ className, checked, disabled, onChange, label, id, ...props }, ref) => {
    return (
      <div className={cn("flex items-center", className)}>
        <input
          ref={ref}
          id={id}
          type="checkbox"
          className="sr-only"
          checked={!!checked}
          disabled={disabled}
          onChange={onChange}
          readOnly
          {...props}
        />
        <button
          type="button"
          role="switch"
          aria-checked={checked}
          aria-labelledby={id}
          disabled={disabled}
          onClick={() => {
            // Trigger onChange as if it was a native checkbox
            const event = {
              target: { checked: !checked }
            } as React.ChangeEvent<HTMLInputElement>;
            onChange?.(event);
          }}
          className={cn(
            "relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 focus-visible:ring-offset-2",
            {
              'bg-blue-600': checked && !disabled,
              'bg-slate-200 dark:bg-slate-700': !checked && !disabled,
              'bg-slate-300 opacity-50 cursor-not-allowed dark:bg-slate-800': disabled,
            }
          )}
        >
          <span className="sr-only">Toggle {label || id}</span>
          <span
            className={cn(
              "pointer-events-none block h-5 w-5 rounded-full bg-white shadow-lg ring-0 transition-transform",
              {
                'translate-x-5': checked,
                'translate-x-0': !checked,
              }
            )}
          />
        </button>
        {label && (
          <label htmlFor={id} className={cn("ml-3 text-sm font-medium", disabled ? "text-slate-400 dark:text-slate-600" : "text-slate-900 dark:text-slate-200")}>
            {label}
          </label>
        )}
      </div>
    );
  }
);
Toggle.displayName = "Toggle";

export { Toggle };
