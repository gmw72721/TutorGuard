import type { DataQuality } from "../../types/tutorguard";
import { AlertCircle } from "lucide-react";

export function DataQualityBanner({ dataQuality }: { dataQuality: DataQuality }) {
  if (!dataQuality) return null;

  const getConfidenceColor = () => {
    switch (dataQuality.confidence) {
      case "high": return "bg-green-50 text-green-700 border-green-200 dark:bg-green-500/10 dark:text-green-400 dark:border-green-900/50";
      case "low": return "bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-900/50";
      default: return "bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-500/10 dark:text-orange-400 dark:border-orange-900/50";
    }
  };

  return (
    <div className={`flex items-center gap-3 p-4 mb-6 rounded-xl border text-sm font-medium ${getConfidenceColor()}`}>
      <AlertCircle className="h-5 w-5 shrink-0" />
      <div>
        Analytics are based on {dataQuality.interaction_count} {dataQuality.uses_simulated_students && !dataQuality.has_real_students ? "simulated " : ""}interactions. Confidence: {dataQuality.confidence}.
        {dataQuality.missing_optional_fields?.length ? ` Missing fields: ${dataQuality.missing_optional_fields.join(", ")}.` : ""}
      </div>
    </div>
  );
}
