import type { CostEfficiencyAnalytics, LatencyAnalytics, ModelUsageAnalytics } from "../../types/tutorguard";

function modelRows(usage: ModelUsageAnalytics) {
  if (Array.isArray(usage.models)) {
    return usage.models.map((row) => ({
      label: row.model,
      detail: row.provider,
      count: row.interaction_count,
    }));
  }
  return Object.entries(usage.models || {}).map(([model, count]) => ({
    label: model,
    detail: undefined,
    count,
  }));
}

export function CostLatencyModelUsage({ cost, latency, usage }: { cost?: CostEfficiencyAnalytics, latency?: LatencyAnalytics, usage?: ModelUsageAnalytics }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {/* Cost & Efficiency */}
      {cost && (
        <div className="flex flex-col gap-3">
          <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200 border-b border-slate-100 dark:border-slate-800 pb-2">Efficiency</h4>
          <div className="flex justify-between text-sm">
            <span className="text-slate-600 dark:text-slate-400">LLM Skip Rate</span>
            <span className="font-semibold text-slate-900 dark:text-slate-50">{cost.skip_rate}%</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-slate-600 dark:text-slate-400">Calls Saved</span>
            <span className="font-semibold text-green-600 dark:text-green-400">{cost.llm_calls_saved}</span>
          </div>
          {cost.estimated_tokens_saved !== undefined && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600 dark:text-slate-400">Est. Tokens Saved</span>
              <span className="font-semibold text-slate-900 dark:text-slate-50">~{cost.estimated_tokens_saved.toLocaleString()}</span>
            </div>
          )}
        </div>
      )}

      {/* Latency */}
      {latency && (
        <div className="flex flex-col gap-3">
          <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200 border-b border-slate-100 dark:border-slate-800 pb-2">Latency</h4>
          <div className="flex justify-between text-sm">
            <span className="text-slate-600 dark:text-slate-400">Average</span>
            <span className="font-semibold text-slate-900 dark:text-slate-50">{latency.average_latency}ms</span>
          </div>
          {latency.p90_latency !== undefined && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600 dark:text-slate-400">P90</span>
              <span className="font-semibold text-slate-900 dark:text-slate-50">{latency.p90_latency}ms</span>
            </div>
          )}
          {latency.average_skipped_latency !== undefined && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600 dark:text-slate-400">Avg Skipped</span>
              <span className="font-semibold text-green-600 dark:text-green-400">{latency.average_skipped_latency}ms</span>
            </div>
          )}
        </div>
      )}

      {/* Model Usage */}
      {usage && (
        <div className="flex flex-col gap-3">
          <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200 border-b border-slate-100 dark:border-slate-800 pb-2">Model Usage</h4>
          {modelRows(usage).map((row) => (
            <div key={`${row.detail || "model"}-${row.label}`} className="flex justify-between gap-3 text-sm">
              <span className="text-slate-600 dark:text-slate-400 truncate w-32" title={row.label}>
                {row.label}
                {row.detail && <span className="text-slate-400"> / {row.detail}</span>}
              </span>
              <span className="font-semibold text-slate-900 dark:text-slate-50">{row.count} calls</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
