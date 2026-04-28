import * as React from "react";
import { cn } from "../../lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'blue' | 'green' | 'orange' | 'red' | 'purple' | 'slate' | 'outline' | 'ghost';
  size?: 'default' | 'sm';
}

function Badge({ className, variant = "default", size = "default", ...props }: BadgeProps) {
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-md font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-slate-400 focus:ring-offset-2",
        {
          'bg-slate-100 text-slate-900 dark:bg-slate-800 dark:text-slate-200': variant === 'default',
          'bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-400': variant === 'blue',
          'bg-green-50 text-green-700 dark:bg-green-500/10 dark:text-green-400': variant === 'green',
          'bg-orange-50 text-orange-700 dark:bg-orange-500/10 dark:text-orange-400': variant === 'orange',
          'bg-red-50 text-red-700 dark:bg-red-500/10 dark:text-red-400': variant === 'red',
          'bg-purple-50 text-purple-700 dark:bg-purple-500/10 dark:text-purple-400': variant === 'purple',
          'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400': variant === 'slate',
          'text-slate-950 border border-slate-200 dark:text-slate-200 dark:border-slate-700': variant === 'outline',
          'text-slate-600 dark:text-slate-400': variant === 'ghost',
          'px-2.5 py-0.5 text-xs': size === 'default',
          'px-2 py-0.5 text-[11px]': size === 'sm',
        },
        className
      )}
      {...props}
    />
  );
}

export { Badge };
