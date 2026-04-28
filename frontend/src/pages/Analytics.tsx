import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { apiClient } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";

import { DataQualityBanner } from "../components/analytics/DataQualityBanner";
import { AnalyticsOverviewCards } from "../components/analytics/AnalyticsOverviewCards";
import { DifficultQuestionCard } from "../components/analytics/DifficultQuestionCard";
import { MisconceptionCard } from "../components/analytics/MisconceptionCard";
import { StruggleDriverBars } from "../components/analytics/StruggleDriverBars";
import { HintStageFunnel } from "../components/analytics/HintStageFunnel";
import { PolicyInterventionChart } from "../components/analytics/PolicyInterventionChart";
import { RequestedVsAllowedTable } from "../components/analytics/RequestedVsAllowedTable";
import { HelpLevelEffectivenessTable } from "../components/analytics/HelpLevelEffectivenessTable";
import { ControlEffectivenessTable } from "../components/analytics/ControlEffectivenessTable";
import { CostLatencyModelUsage } from "../components/analytics/CostLatencyModelUsage";
import { OutcomeProxyCard } from "../components/analytics/OutcomeProxyCard";
import { ProfessorRecommendationCard } from "../components/analytics/ProfessorRecommendationCard";

import type { MisconceptionSignal } from "../types/tutorguard";

function normalizeMisconception(item: MisconceptionSignal | string): MisconceptionSignal {
  if (typeof item === "string") {
    return { label: item };
  }
  return item;
}

export function Analytics() {
  const { data: analytics, isLoading, isError } = useQuery({
    queryKey: ['analyticsSummary'],
    queryFn: apiClient.getAnalytics
  });

  return (
    <div className="flex flex-col h-full w-full">
      <PageHeader
        title="Analytics & Insights"
        subtitle="Understand student struggles and monitor policy performance."
      />

      {isLoading && <LoadingCard label="Loading analytics from the backend..." />}
      {isError && <ErrorCard title="Analytics are unavailable" />}

      {analytics && (
        <div className="flex flex-col gap-8 pb-12">
          {analytics.data_quality && (
            <DataQualityBanner dataQuality={analytics.data_quality} />
          )}

          {analytics.overview && (
            <AnalyticsOverviewCards overview={analytics.overview} />
          )}

          {/* Recommendations */}
          {analytics.recommended_professor_actions && analytics.recommended_professor_actions.length > 0 && (
            <div className="flex flex-col gap-4">
              <h3 className="font-semibold text-xl text-slate-900 dark:text-slate-50">Professor Recommendations</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {analytics.recommended_professor_actions.map((rec, i) => (
                  <ProfessorRecommendationCard key={i} rec={rec} />
                ))}
              </div>
            </div>
          )}

          {/* Difficulty & Misconceptions Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Most Difficult Questions</h3>
              {analytics.most_difficult_questions && analytics.most_difficult_questions.length > 0 ? (
                <div className="flex flex-col gap-4">
                  {analytics.most_difficult_questions.map((q) => (
                    <DifficultQuestionCard key={q.question_id} q={q} />
                  ))}
                </div>
              ) : (
                <div className="text-sm text-slate-500">No question trend data yet.</div>
              )}
            </Card>

            <Card className="p-6 flex flex-col gap-8">
              <div>
                <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Common Misconceptions</h3>
                {analytics.common_misconceptions && analytics.common_misconceptions.length > 0 ? (
                  <div className="flex flex-col gap-0">
                    {analytics.common_misconceptions.map(normalizeMisconception).map((mc, i) => (
                      <MisconceptionCard key={mc.key || i} mc={mc} index={i + 1} />
                    ))}
                  </div>
                ) : (
                  <div className="text-sm text-slate-500">No misconceptions detected yet.</div>
                )}
              </div>

              {analytics.struggle_drivers && analytics.struggle_drivers.length > 0 && (
                <div>
                  <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4 pt-6 border-t border-slate-100 dark:border-slate-800">Primary Struggle Drivers</h3>
                  <StruggleDriverBars drivers={analytics.struggle_drivers} />
                </div>
              )}
            </Card>
          </div>

          {/* Hint Funnel & Outcome Proxies Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {analytics.hint_stage_funnel && (
              <Card className="p-6">
                <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Hint Stage Funnel</h3>
                <HintStageFunnel funnel={analytics.hint_stage_funnel} />
              </Card>
            )}

            {analytics.outcome_proxy && (
              <Card className="p-6">
                <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Outcome Proxy</h3>
                <OutcomeProxyCard data={analytics.outcome_proxy} />
              </Card>
            )}
          </div>

          {/* Policy & Help Effectiveness Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Policy Interventions</h3>
              {analytics.policy_intervention_breakdown ? (
                <PolicyInterventionChart data={analytics.policy_intervention_breakdown} />
              ) : (
                <div className="text-sm text-slate-500">No policy data available.</div>
              )}
            </Card>

            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Requested vs Allowed Help</h3>
              {analytics.requested_vs_allowed_help ? (
                <RequestedVsAllowedTable data={analytics.requested_vs_allowed_help} />
              ) : (
                <div className="text-sm text-slate-500">No request data available.</div>
              )}
            </Card>
          </div>

          {/* Effectiveness Tables */}
          {analytics.help_level_effectiveness && (
            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Help Level Effectiveness</h3>
              <HelpLevelEffectivenessTable data={analytics.help_level_effectiveness} />
            </Card>
          )}

          {analytics.control_effectiveness && (
            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Control Effectiveness</h3>
              <ControlEffectivenessTable data={analytics.control_effectiveness} />
            </Card>
          )}

          {/* System Telemetry Row */}
          {(analytics.cost_efficiency || analytics.latency || analytics.model_usage) && (
            <Card className="p-6">
              <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-50 mb-4">Cost, Latency & Models</h3>
              <CostLatencyModelUsage 
                cost={analytics.cost_efficiency} 
                latency={analytics.latency} 
                usage={analytics.model_usage} 
              />
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
