interface PlanUsageCardProps {
  planName: string;
  callsSavedPercent?: number;
  callsUsed?: number;
  callsTotal?: number;
  resetText?: string;
}

export function PlanUsageCard({ planName, callsSavedPercent, callsUsed, callsTotal, resetText }: PlanUsageCardProps) {
  const isPercentMode = callsSavedPercent !== undefined;
  
  return (
    <div className="flex flex-col p-4 bg-slate-50 border border-slate-200 rounded-xl">
      <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">Plan</div>
      <div className="text-sm font-bold text-blue-700 mb-4">{planName}</div>
      
      <div className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-2">
        <span>{isPercentMode ? "Calls Saved" : "Calls Used"}</span>
        <span className={isPercentMode ? "text-green-600" : "text-slate-900"}>
          {isPercentMode ? `${callsSavedPercent}%` : `${callsUsed?.toLocaleString()} / ${callsTotal?.toLocaleString()}`}
        </span>
      </div>
      
      <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden mb-3">
        {isPercentMode ? (
          <div 
            className="h-full rounded-full bg-gradient-to-r from-purple-500 to-blue-500" 
            style={{ width: `${callsSavedPercent}%` }} 
          />
        ) : (
          <div 
            className="h-full rounded-full bg-gradient-to-r from-blue-500 to-green-500" 
            style={{ width: `${(callsUsed || 0) / (callsTotal || 1) * 100}%` }} 
          />
        )}
      </div>
      
      {resetText && (
        <div className="text-xs text-slate-500 mb-4">{resetText}</div>
      )}
      
      <button className="w-full text-left flex items-center justify-between bg-white border border-slate-200 px-3 py-2 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors">
        View Plan Details <span className="text-slate-400 text-lg leading-none">&rsaquo;</span>
      </button>
    </div>
  );
}
