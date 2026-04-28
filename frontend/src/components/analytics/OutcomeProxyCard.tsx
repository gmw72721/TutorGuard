import React from "react";
import type { OutcomeProxyAnalytics } from "../../types/tutorguard";

function transitionSteps(transition: NonNullable<OutcomeProxyAnalytics["common_transitions"]>[number]) {
  if (typeof transition === "string") {
    return transition.split("->").map((step) => step.trim()).filter(Boolean);
  }
  return [transition.from, transition.to].filter(Boolean);
}

export function OutcomeProxyCard({ data }: { data: OutcomeProxyAnalytics }) {
  if (!data) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-3 gap-4 text-center">
        <div className="bg-green-50 dark:bg-green-500/10 p-4 rounded-xl border border-green-100 dark:border-green-900/30">
          <div className="text-3xl font-bold text-green-600 dark:text-green-400 mb-1">{data.success_proxy_rate}%</div>
          <div className="text-xs font-semibold text-green-800 dark:text-green-300 uppercase tracking-wider">Success Proxy</div>
        </div>
        <div className="bg-blue-50 dark:bg-blue-500/10 p-4 rounded-xl border border-blue-100 dark:border-blue-900/30">
          <div className="text-3xl font-bold text-blue-600 dark:text-blue-400 mb-1">{data.partially_resolved_rate}%</div>
          <div className="text-xs font-semibold text-blue-800 dark:text-blue-300 uppercase tracking-wider">Partial</div>
        </div>
        <div className="bg-slate-50 dark:bg-slate-800/50 p-4 rounded-xl border border-slate-200 dark:border-slate-800">
          <div className="text-3xl font-bold text-slate-600 dark:text-slate-400 mb-1">{data.unresolved_rate}%</div>
          <div className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider">Unresolved</div>
        </div>
      </div>
      <p className="text-xs text-slate-500 dark:text-slate-400 text-center">
        Disclaimer: These are deterministic proxies based on interaction resolution state and subsequent follow-ups. They do not represent final student grades.
      </p>
      
      {data.common_transitions && data.common_transitions.length > 0 && (
        <div className="mt-2">
          <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2">Common Student Pathways</h4>
          <div className="flex flex-col gap-2">
            {data.common_transitions.map((transition, i) => (
              <div key={i} className="text-xs font-mono bg-slate-50 dark:bg-slate-800/50 p-2 rounded border border-slate-100 dark:border-slate-800 text-slate-600 dark:text-slate-300">
                {transitionSteps(transition).map((step, idx, arr) => (
                  <React.Fragment key={idx}>
                    <span className={step.trim() === "resolved" ? "text-green-600 dark:text-green-400 font-bold" : ""}>{step.trim()}</span>
                    {idx < arr.length - 1 && <span className="mx-2 text-slate-400">→</span>}
                  </React.Fragment>
                ))}
                {typeof transition !== "string" && transition.count !== undefined && (
                  <span className="ml-2 text-slate-400">({transition.count})</span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
