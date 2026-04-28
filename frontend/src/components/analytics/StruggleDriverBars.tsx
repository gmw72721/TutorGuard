import type { StruggleDriver } from "../../types/tutorguard";

function getSeverityColor(severity: string) {
  switch (severity) {
    case "high": return "bg-red-500";
    case "medium": return "bg-orange-500";
    default: return "bg-blue-500";
  }
}

export function StruggleDriverBars({ drivers }: { drivers: StruggleDriver[] }) {
  if (!drivers || drivers.length === 0) return null;

  return (
    <div className="flex flex-col gap-4">
      {drivers.map((driver, idx) => (
        <div key={idx} className="flex flex-col gap-1">
          <div className="flex justify-between items-end text-sm">
            <span className="font-semibold text-slate-700 dark:text-slate-200">{driver.driver}</span>
            <span className="font-medium text-slate-500 dark:text-slate-400 text-xs">
              {driver.count} interactions ({driver.percentage}%)
            </span>
          </div>
          <div className="h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden w-full">
            <div 
              className={`h-full ${getSeverityColor(driver.severity)}`} 
              style={{ width: `${Math.max(2, driver.percentage)}%` }} 
            />
          </div>
          {driver.recommended_action && (
            <div className="text-xs text-blue-600 dark:text-blue-400 mt-0.5">
              💡 {driver.recommended_action}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
