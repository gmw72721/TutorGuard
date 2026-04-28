import * as React from "react";
import type { HelpLevel } from "../../types/tutorguard";
import { cn } from "../../lib/utils";
import { Target, Compass, Map, GraduationCap } from "lucide-react";

interface HelpLevelSelectorProps {
  value: HelpLevel;
  onChange: (level: HelpLevel) => void;
  className?: string;
}

const levelData: Record<HelpLevel, { title: string; desc: string; icon: React.ElementType }> = {
  1: { title: "Concept Reminder", desc: "General ideas and vocabulary", icon: Target },
  2: { title: "Strategy Hint", desc: "Approach guidance without steps", icon: Compass },
  3: { title: "Guided Step-by-Step", desc: "One next step at a time", icon: Map },
  4: { title: "Full Teaching Mode", desc: "Detailed teaching when allowed", icon: GraduationCap },
};

export function HelpLevelSelector({ value, onChange, className }: HelpLevelSelectorProps) {
  return (
    <div className={cn("grid grid-cols-1 gap-4 sm:grid-cols-4", className)} role="radiogroup" aria-label="Help Level Selector">
      {([1, 2, 3, 4] as HelpLevel[]).map((level) => {
        const selected = level === value;
        const Icon = levelData[level].icon;

        return (
          <button
            key={level}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(level)}
            className={cn(
              "flex flex-col items-center p-4 text-center rounded-xl border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600",
              selected
                ? "border-blue-600 bg-white shadow-sm ring-1 ring-blue-600 dark:border-blue-500 dark:bg-slate-900 dark:ring-blue-500"
                : "border-slate-200 bg-white hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:hover:bg-slate-800"
            )}
          >
            <div className="flex items-center justify-between w-full mb-3">
              <span className={cn("text-lg font-bold", selected ? "text-blue-600 dark:text-blue-400" : "text-slate-900 dark:text-slate-200")}>
                {level}
              </span>
              <Icon className={cn("h-5 w-5", selected ? "text-blue-600 dark:text-blue-400" : "text-slate-400")} />
            </div>
            <h4 className={cn("font-semibold text-sm mb-1 leading-tight", selected ? "text-blue-700 dark:text-blue-400" : "text-slate-900 dark:text-slate-200")}>
              {levelData[level].title}
            </h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-snug">
              {levelData[level].desc}
            </p>
          </button>
        );
      })}
    </div>
  );
}
