import { Link, useLocation } from "react-router-dom";
import {
  ShieldCheck,
  Home,
  BookOpen,
  ClipboardList,
  FileText,
  MessageCircle,
  BarChart2,
  SlidersHorizontal,
  Moon,
  Sun
} from "lucide-react";
import { cn } from "../../lib/utils";
import { useTheme } from "../../contexts/useTheme";


const navItems = [
  { name: "Dashboard", to: "/dashboard", icon: Home },
  { name: "Courses", to: "/courses", icon: BookOpen },
  { name: "Assignments", to: "/assignments", icon: ClipboardList },
  { name: "Materials", to: "/materials", icon: FileText },
  { name: "Interactions", to: "/interactions", icon: MessageCircle },
  { name: "Analytics", to: "/analytics", icon: BarChart2 },
  { name: "Model Settings", to: "/settings/models", icon: SlidersHorizontal },
];

export function Sidebar() {
  const location = useLocation();
  const { theme, setTheme } = useTheme();

  const checkIsActive = (name: string, to: string) => {
    if (name === "Courses") {
      return location.pathname === "/courses";
    }
    if (name === "Assignments") {
      return location.pathname.startsWith("/assignments") ||
        location.pathname.startsWith("/courses/") ||
        location.pathname.startsWith("/questions");
    }
    return location.pathname.startsWith(to);
  };

  return (
    <div className="flex h-screen w-[260px] flex-col border-r border-slate-200 bg-white dark:bg-slate-900 dark:border-slate-800 shrink-0 fixed left-0 top-0 z-10 transition-colors">
      <div className="flex h-16 items-center pl-[18px] pr-6">
        <div className="flex items-center gap-[6px] text-blue-700 dark:text-blue-500">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-blue-600 text-white dark:bg-blue-600">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-50">TutorGuard</span>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto py-6 px-3 space-y-1">
        {navItems.map((item) => {
          const isActive = checkIsActive(item.name, item.to);

          return (
            <Link
              key={item.name}
              to={item.to}
              className={cn(
                "group flex h-12 items-center gap-3 rounded-xl px-3 font-medium transition-colors relative overflow-hidden",
                isActive
                  ? "bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-400"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/50 dark:hover:text-slate-50"
              )}
            >
              {isActive && (
                <div className="absolute left-0 top-0 bottom-0 w-1 bg-blue-600 dark:bg-blue-500" />
              )}
              <item.icon className={cn("h-5 w-5 shrink-0", isActive ? "text-blue-600 dark:text-blue-400" : "text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-300")} />
              {item.name}
            </Link>
          );
        })}
      </div>

      <div className="p-4 border-t border-slate-200 dark:border-slate-800 transition-colors">
        <button
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2 font-medium text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors dark:text-slate-400 dark:hover:bg-slate-800/50 dark:hover:text-slate-50"
        >
          {theme === "dark" ? <Sun className="h-5 w-5 text-slate-400" /> : <Moon className="h-5 w-5 text-slate-400" />}
          {theme === "dark" ? "Light Mode" : "Dark Mode"}
        </button>
      </div>
    </div>
  );
}
