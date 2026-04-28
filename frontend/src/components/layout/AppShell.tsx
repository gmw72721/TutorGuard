import { Outlet } from "react-router-dom";
import * as React from "react";
import { Sidebar } from "./Sidebar";
import { apiRuntime } from "../../lib/apiClient";

export function AppShell() {
  const dataMode = React.useSyncExternalStore(
    apiRuntime.subscribe,
    apiRuntime.getSnapshot,
    apiRuntime.getSnapshot,
  );

  return (
    <div className="flex min-h-screen w-full bg-slate-50 dark:bg-slate-950 transition-colors">
      <Sidebar />
      <div className="flex flex-1 flex-col pl-[260px]">
        <main className="flex-1">
          <div className="mx-auto w-full max-w-[1280px] p-8">
            {dataMode.usingDemoData && (
              <div className="mb-4 rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-900 shadow-sm dark:border-blue-900/60 dark:bg-blue-950/40 dark:text-blue-200">
                Demo data active. {dataMode.reason}
              </div>
            )}
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
