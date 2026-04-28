import type { HelpLevelEffectiveness } from "../../types/tutorguard";

export function HelpLevelEffectivenessTable({ data }: { data: HelpLevelEffectiveness[] }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-lg">
        <table className="w-full text-left text-sm whitespace-nowrap">
          <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400 text-xs uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
            <tr>
              <th className="px-4 py-2 font-medium">Level</th>
              <th className="px-4 py-2 font-medium">Interactions</th>
              <th className="px-4 py-2 font-medium">Downgrades</th>
              <th className="px-4 py-2 font-medium">Success Rate</th>
              <th className="px-4 py-2 font-medium">Avg Latency</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900">
            {data.map((row, i) => (
              <tr key={i}>
                <td className="px-4 py-2 font-bold text-slate-800 dark:text-slate-200">Level {row.help_level}</td>
                <td className="px-4 py-2 text-slate-600 dark:text-slate-400">{row.interactions}</td>
                <td className="px-4 py-2">
                  <span className={row.downgrades > 0 ? "text-orange-600 dark:text-orange-400 font-semibold" : "text-slate-400"}>
                    {row.downgrades}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-green-600 dark:text-green-400 w-8">{row.success_proxy_rate}%</span>
                    <div className="w-16 h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-green-500" style={{ width: `${row.success_proxy_rate}%` }} />
                    </div>
                  </div>
                </td>
                <td className="px-4 py-2 text-slate-500 text-xs">{row.average_latency}ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-500 dark:text-slate-400 text-center">
        Success rate is a proxy based on student progression and resolution, not actual grades.
      </p>
    </div>
  );
}
