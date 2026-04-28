import type { PolicyInterventionBreakdown } from "../../types/tutorguard";

export function PolicyInterventionChart({ data }: { data: PolicyInterventionBreakdown }) {
  if (!data) return null;

  const items = [
    { label: "Downgrades", value: data.downgrades, color: "bg-orange-500" },
    { label: "Answer Seeking Redirects", value: data.answer_seeking_redirects, color: "bg-amber-500" },
    { label: "Injection Redirects", value: data.prompt_injection_redirects, color: "bg-red-600" },
    { label: "Final Answer Blocked", value: data.final_answer_blocked, color: "bg-blue-500" },
    { label: "Full Solution Blocked", value: data.full_solution_blocked, color: "bg-indigo-500" },
    { label: "Worked Steps Blocked", value: data.worked_steps_blocked, color: "bg-purple-500" },
    { label: "Exact Values Blocked", value: data.exact_values_blocked, color: "bg-pink-500" },
    { label: "Leaks Prevented", value: data.leak_prevented, color: "bg-rose-600" },
  ].filter(item => item.value > 0).sort((a, b) => b.value - a.value);

  const maxValue = Math.max(...items.map(item => item.value), 1);

  return (
    <div className="flex flex-col gap-3">
      {items.map((item, idx) => (
        <div key={idx} className="flex items-center gap-3 text-sm">
          <div className="w-48 shrink-0 text-slate-600 dark:text-slate-400 truncate">{item.label}</div>
          <div className="flex-1 h-5 bg-slate-100 dark:bg-slate-800 rounded overflow-hidden flex items-center relative">
            <div 
              className={`h-full ${item.color} transition-all duration-500`}
              style={{ width: `${Math.max(2, (item.value / maxValue) * 100)}%` }}
            />
          </div>
          <div className="w-8 shrink-0 text-right font-semibold text-slate-700 dark:text-slate-300">{item.value}</div>
        </div>
      ))}
      {items.length === 0 && (
        <div className="text-sm text-slate-500 text-center py-4">No policy interventions recorded.</div>
      )}
    </div>
  );
}
