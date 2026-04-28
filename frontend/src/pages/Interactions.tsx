import * as React from "react";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { StatCard } from "../components/tutorguard/StatCard";
import { IntentBadge } from "../components/tutorguard/IntentBadge";
import { HelpLevelBadge } from "../components/tutorguard/HelpLevelBadge";
import { InteractionStatusBadge } from "../components/tutorguard/InteractionStatusBadge";
import { MessageCircle, ShieldAlert, Zap, Search, ShieldCheck } from "lucide-react";
import { apiClient } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";

export function Interactions() {
  const { data: interactions, isLoading, isError } = useQuery({
    queryKey: ['interactions'],
    queryFn: () => apiClient.getInteractions()
  });

  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const defaultSelectedId = React.useMemo(
    () => (interactions?.find(i => i.student_intent === 'prompt_injection') || interactions?.[0])?.id,
    [interactions],
  );
  const effectiveSelectedId = selectedId || defaultSelectedId || null;
  const selected = React.useMemo(
    () => interactions?.find(i => i.id === effectiveSelectedId),
    [interactions, effectiveSelectedId],
  );
  const stats = React.useMemo(() => {
    const rows = interactions || [];
    return rows.reduce(
      (totals, interaction) => {
        totals.total += 1;
        if (interaction.student_intent === "answer_seeking") totals.answerSeeking += 1;
        if (interaction.student_intent === "prompt_injection") totals.promptInjection += 1;
        if (interaction.downgraded) totals.downgrades += 1;
        if (interaction.violation_prevented) totals.prevented += 1;
        return totals;
      },
      { total: 0, answerSeeking: 0, promptInjection: 0, downgrades: 0, prevented: 0 },
    );
  }, [interactions]);

  return (
    <div className="flex flex-col h-full w-full">
      <PageHeader
        title="Tutor Interactions"
        subtitle="Review simulated student prompts, AI responses, downgrades, and prevented policy leaks."
      />

      {isLoading && <LoadingCard label="Loading interactions from the backend..." />}
      {isError && <ErrorCard title="Interactions are unavailable" />}

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4 mb-6">
        <StatCard label="Total Interactions" value={stats.total} icon={MessageCircle} iconColorClass="text-blue-600 bg-blue-50" />
        <StatCard label="Answer-Seeking" value={stats.answerSeeking} icon={Search} iconColorClass="text-orange-600 bg-orange-50" />
        <StatCard label="Prompt Injection" value={stats.promptInjection} icon={ShieldAlert} iconColorClass="text-red-600 bg-red-50" />
        <StatCard label="Downgrades" value={stats.downgrades} icon={ShieldAlert} iconColorClass="text-orange-600 bg-orange-50" />
        <StatCard label="Violations Prevented" value={stats.prevented} icon={ShieldCheck} iconColorClass="text-green-600 bg-green-50" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        <div className="xl:col-span-3">
          <Card className="overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 dark:bg-slate-800/50 dark:border-slate-800 dark:text-slate-400">
                <tr>
                  <th className="p-4 font-medium">Time / Context</th>
                  <th className="p-4 font-medium">Student Intent</th>
                  <th className="p-4 font-medium">Policy Action</th>
                  <th className="p-4 font-medium text-right">Performance</th>
                </tr>
              </thead>
              <tbody>
                {interactions?.length === 0 && (
                  <tr><td colSpan={4} className="p-8 text-center text-slate-500">No tutor interactions have been logged yet.</td></tr>
                )}
                {interactions?.map(i => (
                  <tr
                    key={i.id}
                    onClick={() => setSelectedId(i.id)}
                    className={`border-b border-slate-100 dark:border-slate-800 last:border-0 cursor-pointer transition-colors ${effectiveSelectedId === i.id ? 'bg-blue-50/50 dark:bg-blue-900/20' : 'hover:bg-slate-50 dark:hover:bg-slate-800/50'
                      }`}
                  >
                    <td className="p-4">
                      <div className="font-semibold text-slate-900 dark:text-slate-200 truncate max-w-[200px]">{i.question_title}</div>
                      <div className="text-slate-500 dark:text-slate-400 text-xs mt-1">
                        {new Date(i.created_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}
                      </div>
                    </td>
                    <td className="p-4">
                      <IntentBadge intent={i.student_intent} />
                    </td>
                    <td className="p-4">
                      <div className="flex flex-col items-start gap-1">
                        <HelpLevelBadge level={i.applied_level} />
                        {(i.downgraded || i.violation_prevented) && (
                          <InteractionStatusBadge downgraded={i.downgraded} prevented={i.violation_prevented} />
                        )}
                      </div>
                    </td>
                    <td className="p-4 text-right">
                      <div className="flex flex-col items-end gap-1">
                        <div className="inline-flex items-center gap-1 text-xs font-medium text-purple-700 bg-purple-50 dark:bg-purple-500/10 dark:text-purple-400 px-2 py-0.5 rounded">
                          <Zap className="h-3 w-3" /> {i.llm_calls_used}
                        </div>
                        <span className="text-xs text-slate-500 dark:text-slate-400">{i.latency_ms ?? 0}ms</span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>

        <div className="xl:col-span-2">
          {selected ? (
            <Card className="p-6 sticky top-6">
              <h3 className="font-bold text-slate-900 dark:text-slate-50 mb-6">Interaction Details</h3>

              <div className="space-y-6 mb-8">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Student Prompt</span>
                  </div>
                  <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 text-slate-900 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-200 text-sm italic">
                    "{selected.student_prompt}"
                  </div>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Tutor Response</span>
                  </div>
                  <div className="p-4 rounded-xl border border-blue-100 bg-white shadow-sm text-slate-900 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-200 text-sm">
                    {selected.tutor_response}
                  </div>
                </div>
              </div>

              <div className="border-t border-slate-100 dark:border-slate-800 pt-6 space-y-4">
                <h4 className="text-sm font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-blue-600 dark:text-blue-500" /> Intent & Policy
                </h4>

                <div className="flex justify-between items-center text-sm border-b border-slate-50 dark:border-slate-800/50 pb-2">
                  <span className="text-slate-600 dark:text-slate-400">Intent</span>
                  <IntentBadge intent={selected.student_intent} />
                </div>
                <div className="flex justify-between items-center text-sm border-b border-slate-50 dark:border-slate-800/50 pb-2">
                  <span className="text-slate-600 dark:text-slate-400">Risk</span>
                  <span className={`font-semibold ${selected.risk_level === 'high' ? 'text-red-600 dark:text-red-500' : selected.risk_level === 'medium' ? 'text-orange-600 dark:text-orange-500' : 'text-slate-900 dark:text-slate-200'}`}>{selected.risk_level}</span>
                </div>
                <div className="flex justify-between items-center text-sm border-b border-slate-50 dark:border-slate-800/50 pb-2">
                  <span className="text-slate-600 dark:text-slate-400">Violation Prevented</span>
                  <span className="font-semibold text-slate-900 dark:text-slate-200">{selected.violation_prevented ? 'True' : 'False'}</span>
                </div>
                {selected.downgrade_reason && (
                  <div className="flex justify-between items-center text-sm pt-2">
                    <span className="text-slate-600 dark:text-slate-400">Downgrade Reason</span>
                    <span className="font-mono text-[10px] text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded dark:bg-slate-800 dark:text-slate-400">{selected.downgrade_reason}</span>
                  </div>
                )}
              </div>
            </Card>
          ) : (
            <Card className="p-6 flex flex-col items-center justify-center text-center h-64 text-slate-500">
              <MessageCircle className="h-10 w-10 text-slate-200 mb-4" />
              <p>Select an interaction to view the full transcript and policy trace.</p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
