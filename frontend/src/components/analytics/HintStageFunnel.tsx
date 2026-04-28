import type { HintStageFunnel } from "../../types/tutorguard";

export function HintStageFunnel({ funnel }: { funnel: HintStageFunnel }) {
  if (!funnel || !funnel.stages || funnel.stages.length === 0) return null;

  const maxCount = Math.max(...funnel.stages.map(s => s.count));

  return (
    <div className="flex flex-col gap-3">
      {funnel.interpretation && (
        <p className="text-sm text-slate-600 dark:text-slate-400 mb-2 italic">
          {funnel.interpretation}
        </p>
      )}
      
      <div className="flex flex-col gap-2">
        {funnel.stages.map((stage, idx) => {
          const width = Math.max(5, (stage.count / maxCount) * 100);
          // Funnel colors getting progressively warmer
          const colorClass = [
            "bg-blue-300 dark:bg-blue-700/50",
            "bg-blue-400 dark:bg-blue-600",
            "bg-indigo-400 dark:bg-indigo-500",
            "bg-violet-400 dark:bg-violet-500",
            "bg-purple-500 dark:bg-purple-500"
          ][idx % 5];

          return (
            <div key={idx} className="flex items-center gap-3">
              <div className="w-32 shrink-0 text-right text-xs font-medium text-slate-600 dark:text-slate-300 truncate" title={stage.stage}>
                {stage.stage}
              </div>
              <div className="flex-1 h-6 bg-slate-50 dark:bg-slate-800/50 rounded flex items-center relative overflow-hidden">
                <div 
                  className={`h-full ${colorClass} transition-all duration-500`}
                  style={{ width: `${width}%` }} 
                />
                <div className="absolute inset-0 flex items-center px-3 text-xs font-bold text-slate-800 dark:text-slate-100 drop-shadow-sm">
                  {stage.count} ({stage.percentage}%)
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
