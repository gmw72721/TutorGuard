import type { ControlEffectiveness } from "../../types/tutorguard";

export function ControlEffectivenessTable({ data }: { data: ControlEffectiveness[] }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-lg">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400 text-xs uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
          <tr>
            <th className="px-4 py-2 font-medium">Control</th>
            <th className="px-4 py-2 font-medium">Status</th>
            <th className="px-4 py-2 font-medium">Blocked</th>
            <th className="px-4 py-2 font-medium">Example Blocked Prompt</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900">
          {data.map((row, i) => (
            <tr key={i} className="align-top">
              <td className="px-4 py-3 font-medium text-slate-800 dark:text-slate-200">
                {row.label || row.control_key}
                {row.recommendation && (
                  <div className="text-xs text-blue-600 dark:text-blue-400 mt-1 font-normal">
                    💡 {row.recommendation}
                  </div>
                )}
              </td>
              <td className="px-4 py-3 text-xs">
                <span className="text-slate-500">Enabled: {row.enabled_count}</span><br/>
                <span className="text-slate-500">Disabled: {row.disabled_count}</span>
              </td>
              <td className="px-4 py-3 font-semibold text-orange-600 dark:text-orange-400">
                {row.blocked_requests}
              </td>
              <td className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400 italic max-w-xs truncate" title={row.example_blocked_prompt}>
                {row.example_blocked_prompt ? `"${row.example_blocked_prompt}"` : "-"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
