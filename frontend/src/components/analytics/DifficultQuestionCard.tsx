import type { DifficultQuestionAnalytics } from "../../types/tutorguard";
import { DifficultyPressureBars } from "./DifficultyPressureBars";

function severityBadge(label: string) {
  const normalized = label.toLowerCase();
  if (normalized === "severe") return "bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-900/50";
  if (normalized === "high") return "bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-500/10 dark:text-orange-400 dark:border-orange-900/50";
  return "bg-slate-50 text-slate-700 border-slate-200 dark:bg-slate-800/70 dark:text-slate-300 dark:border-slate-800";
}

export function DifficultQuestionCard({ q }: { q: DifficultQuestionAnalytics }) {
  return (
    <div className="border border-slate-200 dark:border-slate-800 rounded-xl p-4 bg-white dark:bg-slate-900">
      <div className="flex justify-between items-start gap-4 mb-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-900 dark:text-slate-50 text-sm">
              {q.rank}. {q.title}
            </span>
            <span className={`text-[10px] px-2 py-0.5 rounded-full border uppercase tracking-wider font-bold ${severityBadge(q.difficulty_label)}`}>
              {q.difficulty_label}
            </span>
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            {q.course_title && q.assignment_title ? `${q.course_title} • ${q.assignment_title}` : "Unknown Assignment"}
          </div>
        </div>
        <div className="text-right shrink-0">
          <div className="text-sm font-bold text-slate-900 dark:text-slate-50">{q.difficulty_score} <span className="font-normal text-slate-500 text-xs">Score</span></div>
          <div className="text-xs text-slate-500 mt-0.5">{q.total_interactions} attempts</div>
        </div>
      </div>

      <DifficultyPressureBars learning={q.learning_difficulty_score} policy={q.policy_pressure_score} />

      <div className="mt-4 flex flex-col gap-2 text-sm">
        {q.top_struggle_reasons && q.top_struggle_reasons.length > 0 && (
          <div className="flex gap-2 text-slate-600 dark:text-slate-400">
            <span className="font-medium text-slate-700 dark:text-slate-300 shrink-0">Top issue:</span>
            <span className="truncate" title={q.top_struggle_reasons[0]}>{q.top_struggle_reasons[0]}</span>
          </div>
        )}
        {q.dominant_misconceptions && q.dominant_misconceptions.length > 0 && (
          <div className="flex gap-2 text-slate-600 dark:text-slate-400">
            <span className="font-medium text-slate-700 dark:text-slate-300 shrink-0">Misconception:</span>
            <span className="truncate" title={q.dominant_misconceptions[0]}>{q.dominant_misconceptions[0]}</span>
          </div>
        )}
        {q.suggested_professor_action && (
          <div className="flex gap-2 text-blue-700 dark:text-blue-400 bg-blue-50 dark:bg-blue-500/10 p-2 rounded-lg mt-1">
            <span className="font-medium shrink-0">Action:</span>
            <span>{q.suggested_professor_action}</span>
          </div>
        )}
      </div>
    </div>
  );
}
