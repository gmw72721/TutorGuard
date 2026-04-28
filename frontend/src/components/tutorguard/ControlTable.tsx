import type { AdaptiveControl } from "../../types/tutorguard";
import { Toggle } from "../ui/Toggle";
import { cn } from "../../lib/utils";

interface ControlTableProps {
  controls: AdaptiveControl[];
  onControlToggle: (controlId: string, checked: boolean) => void;
  className?: string;
}

export function ControlTable({ controls, onControlToggle, className }: ControlTableProps) {
  return (
    <div className={cn("rounded-2xl border border-slate-200 bg-white dark:bg-slate-900 dark:border-slate-800 overflow-hidden shadow-sm", className)}>
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <tbody>
            {controls.map((control, index) => (
              <tr
                key={control.id}
                className={cn(
                  "border-b border-slate-200 dark:border-slate-800 last:border-0 hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors",
                  !control.enabled && "opacity-60"
                )}
              >
                <td className="p-4 w-12 text-center align-middle">
                  <div className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-blue-50 dark:bg-blue-500/10 text-blue-700 dark:text-blue-400 font-semibold text-xs">
                    {index + 1}
                  </div>
                </td>
                <td className="p-4 align-middle">
                  <div className="font-semibold text-slate-900 dark:text-slate-200 mb-0.5">{control.label}</div>
                  <div className="text-slate-500 dark:text-slate-400 leading-snug text-xs">{control.description}</div>
                </td>
                <td className="p-4 align-middle text-right">
                  <Toggle
                    id={`toggle-${control.id}`}
                    checked={control.current_value === true && control.enabled}
                    disabled={!control.enabled}
                    onChange={(e) => onControlToggle(control.id, e.target.checked)}
                  />
                </td>
              </tr>
            ))}
            {controls.length === 0 && (
              <tr>
                <td colSpan={3} className="p-8 text-center text-slate-500 dark:text-slate-400">
                  No adaptive controls configured for this question.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
