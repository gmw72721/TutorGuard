import * as React from "react";
import { cn } from "../../lib/utils";

interface MetadataTileProps {
  label: string;
  value: React.ReactNode;
  icon?: React.ElementType;
  iconColorClass?: string;
  fullWidth?: boolean;
}

export function MetadataTile({ label, value, icon: Icon, iconColorClass = "text-slate-500", fullWidth }: MetadataTileProps) {
  return (
    <div className={cn("flex flex-col p-2 rounded-lg border border-slate-200 bg-white dark:bg-slate-800 dark:border-slate-700 shadow-sm", fullWidth ? "col-span-full" : "")}>
      <div className="flex items-center gap-1.5 mb-0.5">
        {Icon && <Icon className={cn("h-3.5 w-3.5", iconColorClass)} />}
        <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">{label}</span>
      </div>
      <div className="font-medium text-slate-900 dark:text-slate-200 text-[11px] pl-5">{value}</div>
    </div>
  );
}

interface MetadataGridProps {
  children: React.ReactNode;
  className?: string;
}

export function MetadataGrid({ children, className }: MetadataGridProps) {
  return (
    <div className={cn("grid grid-cols-2 gap-2", className)}>
      {children}
    </div>
  );
}
