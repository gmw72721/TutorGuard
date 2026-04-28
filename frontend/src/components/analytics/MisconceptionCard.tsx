import type { MisconceptionSignal } from "../../types/tutorguard";

function severityClasses(severity?: string) {
  if (severity === "severe" || severity === "high") {
    return "border-red-200 bg-red-50 text-red-700 dark:border-red-900/50 dark:bg-red-500/10 dark:text-red-400";
  }
  if (severity === "medium") {
    return "border-orange-200 bg-orange-50 text-orange-700 dark:border-orange-900/50 dark:bg-orange-500/10 dark:text-orange-400";
  }
  return "border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-800 dark:bg-slate-800/70 dark:text-slate-300";
}

export function MisconceptionCard({ mc, index }: { mc: MisconceptionSignal; index: number }) {
  const evidenceCount = mc.evidence_count || mc.evidence?.length || 0;
  
  return (
    <div className="flex gap-4 border-b border-slate-100 dark:border-slate-800 pb-5 last:border-0 last:pb-0">
      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-orange-50 text-orange-600 dark:bg-orange-500/10 dark:text-orange-400 font-bold text-sm shrink-0 mt-1">
        {index}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <span className="text-base font-semibold text-slate-800 dark:text-slate-200">{mc.label}</span>
          {mc.severity && (
            <span className={`rounded-full border px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider ${severityClasses(mc.severity)}`}>
              {mc.severity}
            </span>
          )}
          {evidenceCount > 0 && (
            <span className="text-xs font-medium text-slate-500 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded-md">
              {evidenceCount} signal{evidenceCount === 1 ? "" : "s"}
            </span>
          )}
        </div>
        
        {mc.concept_area && (
          <div className="text-xs text-slate-500 dark:text-slate-400 mb-2">
            Concept Area: <span className="font-medium text-slate-700 dark:text-slate-300">{mc.concept_area}</span>
            {mc.question_ids && ` • Affects ${mc.question_ids.length} question(s)`}
          </div>
        )}

        {mc.description && (
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-400 mb-3">{mc.description}</p>
        )}

        {(mc.example_student_prompts?.length || mc.evidence?.length) ? (
          <div className="mt-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg p-3 border border-slate-100 dark:border-slate-800">
            <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2 block">Example Student Prompts</span>
            <ul className="space-y-2">
              {(mc.example_student_prompts || mc.evidence?.map(e => e.prompt_snippet) || []).slice(0, 2).map((prompt, i) => (
                <li key={i} className="text-sm text-slate-700 dark:text-slate-300 italic border-l-2 border-orange-300 dark:border-orange-500/50 pl-3 py-0.5">
                  "{prompt}"
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {mc.recommended_professor_action && (
          <div className="mt-3 flex gap-2 items-start text-sm bg-blue-50 dark:bg-blue-500/10 text-blue-800 dark:text-blue-300 p-3 rounded-lg border border-blue-100 dark:border-blue-900/30">
            <span className="font-semibold shrink-0">Recommendation:</span>
            <span>{mc.recommended_professor_action}</span>
          </div>
        )}
      </div>
    </div>
  );
}
