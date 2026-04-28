import * as React from "react";
import { cn } from "../../lib/utils";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline' | 'quick-test';
  size?: 'sm' | 'md' | 'lg' | 'icon';
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'primary', size = 'md', ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center rounded-xl font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 disabled:pointer-events-none disabled:opacity-50",
          {
            'bg-blue-600 text-white hover:bg-blue-700 shadow-sm dark:bg-blue-600 dark:hover:bg-blue-700': variant === 'primary',
            'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 hover:text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-200 dark:border-slate-700 dark:hover:bg-slate-700 dark:hover:text-slate-50': variant === 'secondary',
            'bg-white border border-slate-200 text-blue-600 hover:bg-blue-50 dark:bg-transparent dark:border-slate-700 dark:text-blue-400 dark:hover:bg-slate-800': variant === 'outline',
            'bg-white text-blue-600 border border-blue-200 hover:bg-blue-50/50 shadow-sm rounded-full dark:bg-transparent dark:border-blue-900/50 dark:text-blue-400 dark:hover:bg-slate-800': variant === 'quick-test',
            'hover:bg-slate-100 hover:text-slate-900 text-slate-600 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-slate-50': variant === 'ghost',
            'bg-red-600 text-white hover:bg-red-700 shadow-sm': variant === 'danger',
            'h-9 px-3 text-xs': size === 'sm',
            'h-10 px-4 py-2 text-sm': size === 'md',
            'h-12 px-6 py-3 text-base': size === 'lg',
            'h-9 w-9 p-0': size === 'icon',
          },
          className
        )}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export { Button };
