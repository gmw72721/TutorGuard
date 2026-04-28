import * as React from "react";
import { Search } from "lucide-react";
import { Input } from "../ui/Input";

interface TopBarProps {
  greeting?: string;
  actions?: React.ReactNode;
}

export function TopBar({ greeting, actions }: TopBarProps) {
  return (
    <div className="mb-8 flex h-14 items-center justify-between gap-4">
      {greeting && (
        <div className="text-xl font-bold tracking-tight text-slate-900 shrink-0 dark:text-slate-50">
          {greeting}
        </div>
      )}

      <div className="flex flex-1 items-center max-w-md relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
        <Input
          placeholder="Search courses, assignments, questions..."
          className="pl-9 h-10 bg-white border-slate-200 dark:bg-slate-900 dark:border-slate-800 dark:text-slate-50"
        />
        <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-1">
          <kbd className="inline-flex h-5 items-center gap-1 rounded border border-slate-200 bg-slate-50 px-1.5 font-mono text-[10px] font-medium text-slate-500 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400">
            <span className="text-xs">⌘</span>K
          </kbd>
        </div>
      </div>

      {actions && (
        <div className="flex shrink-0 items-center gap-3 ml-4">
          {actions}
        </div>
      )}
    </div>
  );
}
