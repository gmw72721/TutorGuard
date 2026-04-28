import type { RequestedVsAllowedHelp } from "../../types/tutorguard";
import { AlertCircle } from "lucide-react";

function helpTypeLabel(type: RequestedVsAllowedHelp["top_requested_help_types"][number]) {
  if (typeof type === "string") return type;
  return type.count === undefined ? type.requested_help_type : `${type.requested_help_type} (${type.count})`;
}

export function RequestedVsAllowedTable({ data }: { data: RequestedVsAllowedHelp }) {
  if (!data) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-slate-50 dark:bg-slate-800/50 p-3 rounded-lg border border-slate-100 dark:border-slate-800">
          <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2">Top Requested</h4>
          <ul className="text-sm font-medium text-slate-700 dark:text-slate-300 space-y-1">
            {data.top_requested_help_types.map((type, i) => <li key={i}>• {helpTypeLabel(type)}</li>)}
          </ul>
        </div>
        <div className="bg-orange-50 dark:bg-orange-500/10 p-3 rounded-lg border border-orange-100 dark:border-orange-900/30">
          <h4 className="text-xs font-semibold text-orange-600 dark:text-orange-400 uppercase tracking-wider mb-2">Top Blocked</h4>
          <ul className="text-sm font-medium text-orange-800 dark:text-orange-300 space-y-1">
            {data.top_blocked_help_types.map((type, i) => <li key={i}>• {helpTypeLabel(type)}</li>)}
          </ul>
        </div>
      </div>

      <div className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 px-3 py-2 rounded-md">
        <AlertCircle className="w-4 h-4 text-orange-500" />
        <span className="font-semibold text-slate-800 dark:text-slate-200">{data.blocked_redirected_request_count}</span> requests were blocked or redirected due to policy.
      </div>
      
      {data.rows_by_question && data.rows_by_question.length > 0 && (
        <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-lg">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400 text-xs uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-4 py-2 font-medium">Question ID</th>
                <th className="px-4 py-2 font-medium">Requested</th>
                <th className="px-4 py-2 font-medium">Allowed</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900">
              {data.rows_by_question.map((row, i) => (
                <tr key={i}>
                  <td className="px-4 py-2 font-mono text-xs text-slate-500">{row.question_id}</td>
                  <td className="px-4 py-2 text-red-600 dark:text-red-400">{row.requested}</td>
                  <td className="px-4 py-2 text-green-600 dark:text-green-400">{row.allowed}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
