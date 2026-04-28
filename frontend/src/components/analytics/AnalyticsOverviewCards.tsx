import type { AnalyticsOverview } from "../../types/tutorguard";
import { Card } from "../ui/Card";

function Stat({ label, value, subValue, invert }: { label: string; value: number | string; subValue?: string, invert?: boolean }) {
  const valueColor = invert ? "text-red-600 dark:text-red-400" : "text-slate-900 dark:text-slate-50";
  return (
    <div className="flex flex-col gap-1 p-4 bg-slate-50/50 dark:bg-slate-800/50 rounded-lg border border-slate-100 dark:border-slate-800">
      <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">{label}</span>
      <div className="flex items-baseline gap-2">
        <span className={`text-2xl font-bold ${valueColor}`}>{value}</span>
        {subValue && <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{subValue}</span>}
      </div>
    </div>
  );
}

export function AnalyticsOverviewCards({ overview }: { overview: AnalyticsOverview }) {
  if (!overview) return null;

  return (
    <Card className="p-6 mb-6">
      <h3 className="font-semibold text-slate-900 dark:text-slate-50 mb-4">Overview</h3>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="Interactions" value={overview.total_interactions} />
        <Stat label="Students" value={overview.unique_students || overview.simulated_students || 0} subValue={overview.simulated_students ? "(simulated)" : undefined} />
        <Stat label="Answer Seeking" value={overview.answer_seeking_attempts} invert={overview.answer_seeking_attempts > 0} />
        <Stat label="Prompt Injection" value={overview.prompt_injection_attempts} invert={overview.prompt_injection_attempts > 0} />
        <Stat label="Downgrades" value={overview.downgrades_applied} />
        <Stat label="Leaks Prevented" value={overview.policy_leaks_prevented} />
        <Stat label="LLM Calls Saved" value={overview.llm_calls_saved || Math.round(overview.total_interactions * (overview.llm_calls_saved_percent / 100))} subValue={`${overview.llm_calls_saved_percent}%`} />
        {overview.avg_applied_help_level && <Stat label="Avg Help Level" value={overview.avg_applied_help_level.toFixed(1)} />}
      </div>
    </Card>
  );
}
