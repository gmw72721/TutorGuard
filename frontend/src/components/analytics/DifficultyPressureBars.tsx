
export function DifficultyPressureBars({ learning, policy }: { learning?: number; policy?: number }) {
  if (learning === undefined && policy === undefined) return null;
  
  return (
    <div className="flex flex-col gap-2 mt-3">
      {learning !== undefined && (
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 w-24 shrink-0">Learning Difficulty</span>
          <div className="flex-1 h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
            <div className="h-full bg-blue-500" style={{ width: `${Math.min(100, Math.max(5, learning))}%` }} />
          </div>
          <span className="text-xs font-medium text-slate-700 dark:text-slate-300 w-6">{learning}</span>
        </div>
      )}
      {policy !== undefined && (
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 w-24 shrink-0">Policy Pressure</span>
          <div className="flex-1 h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
            <div className="h-full bg-orange-500" style={{ width: `${Math.min(100, Math.max(5, policy))}%` }} />
          </div>
          <span className="text-xs font-medium text-slate-700 dark:text-slate-300 w-6">{policy}</span>
        </div>
      )}
    </div>
  );
}
