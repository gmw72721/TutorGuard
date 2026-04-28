import { cn } from "../../lib/utils";
import { TriangleAlert } from "lucide-react";

interface PolicyWarningCardProps {
  warnings: string[];
  variant?: "warning" | "danger";
  className?: string;
}

export function PolicyWarningCard({ warnings, variant = "warning", className }: PolicyWarningCardProps) {
  if (!warnings || warnings.length === 0) return null;

  return (
    <div
      className={cn(
        "rounded-xl border p-4 shadow-sm",
        {
          "border-orange-200 bg-orange-50/50": variant === "warning",
          "border-red-200 bg-red-50": variant === "danger",
        },
        className
      )}
    >
      <div className="flex items-center gap-2 mb-3">
        <TriangleAlert className={cn("h-5 w-5", variant === "warning" ? "text-orange-600" : "text-red-600")} />
        <h4 className={cn("font-semibold", variant === "warning" ? "text-orange-900" : "text-red-900")}>
          Policy Warnings
        </h4>
      </div>
      <ul className="space-y-2">
        {warnings.map((warning, idx) => (
          <li key={idx} className="flex items-start gap-2">
            <TriangleAlert className={cn("h-4 w-4 mt-0.5 shrink-0", variant === "warning" ? "text-orange-500" : "text-red-500")} />
            <span className={cn("text-sm", variant === "warning" ? "text-orange-800" : "text-red-800")}>
              {warning}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
