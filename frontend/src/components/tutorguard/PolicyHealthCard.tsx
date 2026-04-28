import { Badge } from "../ui/Badge";
import { AlertTriangle, ShieldCheck } from "lucide-react";
import { cn } from "../../lib/utils";

type PolicyHealthCardProps = {
  className?: string;
  warningCount: number;
  interactionCount: number;
  preventedCount: number;
};

export function PolicyHealthCard({
  className,
  warningCount,
  interactionCount,
  preventedCount,
}: PolicyHealthCardProps) {
  const needsReview = warningCount > 0;
  const Icon = needsReview ? AlertTriangle : ShieldCheck;

  return (
    <div className={cn("rounded-2xl border border-slate-200 bg-white p-6 shadow-sm flex flex-col dark:bg-slate-900 dark:border-slate-800", className)}>
      <div className="flex items-center justify-between mb-6">
        <h3 className="font-semibold text-slate-900 dark:text-slate-50">Policy Health</h3>
        <Badge variant={needsReview ? "orange" : "green"}>{needsReview ? "Needs Review" : "Clear"}</Badge>
      </div>
      
      <div className="flex items-center gap-6 mb-6">
        <div className={cn(
          "relative flex items-center justify-center h-20 w-20 rounded-full border-4 shrink-0",
          needsReview
            ? "border-orange-500 bg-orange-50 dark:bg-orange-500/10 dark:border-orange-600"
            : "border-green-500 bg-green-50 dark:bg-green-500/10 dark:border-green-600"
        )}>
          <Icon className={cn("h-8 w-8", needsReview ? "text-orange-600 dark:text-orange-500" : "text-green-600 dark:text-green-500")} />
        </div>
        <p className="text-slate-700 font-medium leading-snug dark:text-slate-300">
          {warningCount === 0 ? "No policy warnings are currently reported." : `${warningCount} policy warning${warningCount === 1 ? "" : "s"} need review.`}
        </p>
      </div>
      
      <p className="text-sm text-slate-500 mb-6 dark:text-slate-400">
        Based on {interactionCount} tutor interaction{interactionCount === 1 ? "" : "s"} and {preventedCount} prevented policy leak{preventedCount === 1 ? "" : "s"}.
      </p>
      
      <div className="mt-auto">
        <a href="#" className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center">
          View policy summary <span className="ml-1 leading-none text-lg">&rarr;</span>
        </a>
      </div>
    </div>
  );
}
