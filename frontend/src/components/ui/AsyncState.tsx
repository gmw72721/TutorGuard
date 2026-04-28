import { AlertTriangle, Loader2 } from "lucide-react";
import { Card } from "./Card";

export function LoadingCard({ label = "Loading data..." }: { label?: string }) {
  return (
    <Card className="p-6 flex items-center gap-3 text-sm text-slate-500 dark:text-slate-400">
      <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
      {label}
    </Card>
  );
}

export function ErrorCard({ title = "Unable to load data", message }: { title?: string; message?: string }) {
  return (
    <Card className="p-6 border-orange-200 bg-orange-50/50 dark:bg-orange-900/10 dark:border-orange-900/50">
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-orange-600 dark:text-orange-400 shrink-0" />
        <div>
          <h3 className="font-semibold text-orange-900 dark:text-orange-300">{title}</h3>
          <p className="mt-1 text-sm text-orange-800 dark:text-orange-300">
            {message || "Check that the backend is running and VITE_API_BASE_URL points to the FastAPI server."}
          </p>
        </div>
      </div>
    </Card>
  );
}

export function EmptyState({ title, message }: { title: string; message: string }) {
  return (
    <Card className="p-8 text-center">
      <h3 className="font-semibold text-slate-900 dark:text-slate-50">{title}</h3>
      <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{message}</p>
    </Card>
  );
}
