import { Card } from "../ui/Card";
import { cn } from "../../lib/utils";
import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  iconColorClass?: string;
  linkText?: string;
  href?: string;
  className?: string;
}

export function StatCard({ label, value, icon: Icon, iconColorClass = "text-blue-600 bg-blue-50", linkText, href, className }: StatCardProps) {
  return (
    <Card className={cn("flex flex-col p-5", className)}>
      <div className={cn("flex h-10 w-10 items-center justify-center rounded-[10px] mb-4", iconColorClass)}>
        <Icon className="h-5 w-5" />
      </div>
      <div className="flex-1">
        <h3 className="text-sm font-medium text-slate-500 mb-1 dark:text-slate-400">{label}</h3>
        <div className="text-3xl font-bold text-slate-900 dark:text-slate-50">{value}</div>
      </div>
      {linkText && (
        <div className="mt-4">
          <a href={href || "#"} className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center">
            {linkText} <span className="ml-1 text-lg leading-none">&rarr;</span>
          </a>
        </div>
      )}
    </Card>
  );
}
