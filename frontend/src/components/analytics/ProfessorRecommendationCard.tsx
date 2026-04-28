import type { ProfessorRecommendation } from "../../types/tutorguard";
import { Lightbulb, AlertTriangle, Info } from "lucide-react";

export function ProfessorRecommendationCard({ rec }: { rec: ProfessorRecommendation }) {
  const getPriorityStyles = () => {
    switch (rec.priority) {
      case "high": return "border-red-200 bg-red-50 dark:bg-red-500/10 dark:border-red-900/50 text-red-800 dark:text-red-300";
      case "medium": return "border-orange-200 bg-orange-50 dark:bg-orange-500/10 dark:border-orange-900/50 text-orange-800 dark:text-orange-300";
      default: return "border-blue-200 bg-blue-50 dark:bg-blue-500/10 dark:border-blue-900/50 text-blue-800 dark:text-blue-300";
    }
  };

  const Icon = rec.priority === "high" ? AlertTriangle : rec.priority === "medium" ? Lightbulb : Info;

  return (
    <div className={`p-4 rounded-xl border flex gap-4 ${getPriorityStyles()}`}>
      <Icon className="h-6 w-6 mt-0.5 shrink-0" />
      <div className="flex-1">
        <div className="flex items-center gap-2 mb-1">
          <span className="font-bold text-sm uppercase tracking-wider">{rec.category}</span>
          <span className="text-xs px-2 py-0.5 rounded-full border bg-white/50 dark:bg-black/20 font-semibold border-current opacity-80 uppercase tracking-wider">
            {rec.priority} Priority
          </span>
        </div>
        <h4 className="text-lg font-semibold mb-2">{rec.title}</h4>
        <p className="text-sm mb-3 opacity-90">{rec.reason}</p>
        
        {rec.evidence_bullets && rec.evidence_bullets.length > 0 && (
          <ul className="text-sm list-disc list-inside mb-4 opacity-80 space-y-1">
            {rec.evidence_bullets.map((bullet, i) => <li key={i}>{bullet}</li>)}
          </ul>
        )}
        
        <div className="bg-white/60 dark:bg-black/30 p-3 rounded-lg border border-current border-opacity-20 text-sm font-medium">
          <span className="font-bold">Suggested Action: </span>{rec.suggested_action}
        </div>
      </div>
    </div>
  );
}
