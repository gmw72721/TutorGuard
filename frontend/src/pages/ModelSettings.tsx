import * as React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Toggle } from "../components/ui/Toggle";
import { Select } from "../components/ui/Select";
import { Input } from "../components/ui/Input";
import { ShieldCheck, Cpu, Zap, Lock } from "lucide-react";
import { apiClient, apiRuntime } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";
import type { ModelConfig } from "../types/tutorguard";

export function ModelSettings() {
  const queryClient = useQueryClient();
  const { data: config, isLoading, isError } = useQuery({
    queryKey: ['modelConfig'],
    queryFn: apiClient.getModelConfig
  });
  const [draft, setDraft] = React.useState<ModelConfig | null>(null);

  if (config && draft?.id !== config.id) {
    setDraft(JSON.parse(JSON.stringify(config)) as ModelConfig);
  }

  const saveConfig = useMutation({
    mutationFn: () => apiClient.updateModelConfig(draft!),
    onSuccess: (saved) => {
      setDraft(JSON.parse(JSON.stringify(saved)) as ModelConfig);
      queryClient.setQueryData(['modelConfig'], saved);
    },
  });

  const updateDraft = <K extends keyof ModelConfig>(key: K, value: ModelConfig[K]) => {
    setDraft((current) => current ? { ...current, [key]: value } : current);
  };

  const updateReasoningPolicy = (key: string, value: string | number | boolean) => {
    setDraft((current) => current ? {
      ...current,
      reasoning_policy: { ...current.reasoning_policy, [key]: value },
    } : current);
  };

  if (isLoading) return <LoadingCard label="Loading model configuration from the backend..." />;
  if (isError || !config || !draft) return <ErrorCard title="Model configuration is unavailable" />;

  return (
    <div className="flex flex-col h-full w-full max-w-[900px] mx-auto pb-10">
      <PageHeader
        title="Model Settings & Cost Controls"
        subtitle="Configure LLM providers, model selection, and deterministic safety skips."
        actions={
          <Button variant="primary" className="gap-2" onClick={() => saveConfig.mutate()} disabled={saveConfig.isPending}>
            <Lock className="h-4 w-4" /> {saveConfig.isPending ? "Saving..." : "Save Configuration"}
          </Button>
        }
      />

      {(saveConfig.isSuccess || saveConfig.isError) && (
        <div className={`mb-4 rounded-xl border px-4 py-3 text-sm font-medium ${
          saveConfig.isSuccess
            ? "border-green-200 bg-green-50 text-green-800 dark:border-green-900/60 dark:bg-green-950/30 dark:text-green-300"
            : "border-orange-200 bg-orange-50 text-orange-800 dark:border-orange-900/60 dark:bg-orange-950/30 dark:text-orange-300"
        }`}>
          {saveConfig.isSuccess
            ? apiRuntime.isUsingDemoData() ? "Saved locally in demo mode." : "Model configuration saved."
            : "Model configuration save failed. If fallback is active, changes are local/demo only."}
        </div>
      )}

      <div className="space-y-8">
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-6 border-b border-slate-100 dark:border-slate-800 pb-4">
            <Cpu className="h-5 w-5 text-blue-600 dark:text-blue-500" />
            <h3 className="font-bold text-slate-900 dark:text-slate-50 text-lg">Tutor Model Selection</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1.5">Primary Tutor Provider</label>
              <Select value={draft.tutor_response_provider} onChange={(event) => updateDraft("tutor_response_provider", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200">
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="gemini">Gemini</option>
                <option value="xai">xAI</option>
                <option value="mock">Mock (Testing)</option>
              </Select>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">Used for Help Levels 1-4.</p>
            </div>
            <div>
              <label className="block text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1.5">Primary Tutor Model</label>
              <Input value={draft.tutor_response_model} onChange={(event) => updateDraft("tutor_response_model", event.target.value)} className="font-mono text-sm" />
            </div>
          </div>

          <div className="mt-6 pt-6 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1.5">Control Generator Provider</label>
              <Select value={draft.control_generator_provider} onChange={(event) => updateDraft("control_generator_provider", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200">
                <option value="mock">Mock</option>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="gemini">Gemini</option>
                <option value="xai">xAI</option>
              </Select>
            </div>
            <div>
              <label className="block text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1.5">Control Generator Model</label>
              <Input value={draft.control_generator_model} onChange={(event) => updateDraft("control_generator_model", event.target.value)} className="font-mono text-sm" />
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center gap-2 mb-6 border-b border-slate-100 dark:border-slate-800 pb-4">
            <Zap className="h-5 w-5 text-orange-600 dark:text-orange-500" />
            <h3 className="font-bold text-slate-900 dark:text-slate-50 text-lg">Cost Optimization</h3>
          </div>

          <div className="space-y-6">
            <div className="flex items-start justify-between">
              <div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1">Deterministic Prompt Injection Block</h4>
                <p className="text-sm text-slate-500 dark:text-slate-400 max-w-lg">
                  Use exact-match detection for common injection patterns to block queries before the LLM call.
                </p>
              </div>
              <Toggle id="opt-2" checked={draft.reasoning_policy.skip_llm_for_prompt_injection} onChange={(event) => updateReasoningPolicy("skip_llm_for_prompt_injection", event.target.checked)} />
            </div>

            <div className="flex items-start justify-between">
              <div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1">Skip LLM for Obvious Answer-Seeking</h4>
                <p className="text-sm text-slate-500 dark:text-slate-400 max-w-lg">
                  Redirect clear answer-seeking attempts before spending a tutor-model call.
                </p>
              </div>
              <Toggle id="opt-answers" checked={draft.reasoning_policy.skip_llm_for_obvious_answer_seeking} onChange={(event) => updateReasoningPolicy("skip_llm_for_obvious_answer_seeking", event.target.checked)} />
            </div>

            <div className="flex items-start justify-between">
              <div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-300 mb-1">Strict One-Call Limit</h4>
                <p className="text-sm text-slate-500 dark:text-slate-400 max-w-lg">
                  Enforce a maximum of one LLM API call per student request. If controls or intent analysis fail, return a safe fallback.
                </p>
              </div>
              <Input
                type="number"
                min={1}
                value={draft.reasoning_policy.max_llm_calls_per_student_turn}
                onChange={(event) => updateReasoningPolicy("max_llm_calls_per_student_turn", Number(event.target.value))}
                className="w-24 font-mono text-sm"
              />
            </div>
          </div>
        </Card>

        <Card className="p-6 border-blue-200 bg-blue-50/30 dark:bg-blue-900/10 dark:border-blue-900/50">
          <div className="flex items-center gap-2 mb-6 border-b border-blue-100 dark:border-slate-800 pb-4">
            <ShieldCheck className="h-5 w-5 text-blue-600 dark:text-blue-500" />
            <h3 className="font-bold text-slate-900 dark:text-slate-50 text-lg">Reasoning Effort Policy</h3>
          </div>

          <p className="text-sm text-slate-700 dark:text-slate-300 mb-6">
            Reasoning effort is strictly controlled by backend policy mapped to the Effective Help Level. Students cannot override this.
          </p>

          <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden bg-white dark:bg-slate-900">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 dark:bg-slate-800/50 dark:border-slate-800 dark:text-slate-400">
                <tr>
                  <th className="p-3 font-medium">Context</th>
                  <th className="p-3 font-medium">Reasoning Policy</th>
                  <th className="p-3 font-medium">Max Output Tokens</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-slate-100 dark:border-slate-800/50">
                  <td className="p-3 font-medium text-slate-900 dark:text-slate-200">Level 1 (Concept Reminder)</td>
                  <td className="p-3">
                    <Select value={draft.reasoning_policy.level_1_effort} onChange={(event) => updateReasoningPolicy("level_1_effort", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200 min-w-[120px]">
                      <option value="none">None</option>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </Select>
                  </td>
                  <td className="p-3">
                    <Input type="number" min={1} value={draft.reasoning_policy.level_1_max_output_tokens} onChange={(event) => updateReasoningPolicy("level_1_max_output_tokens", Number(event.target.value))} className="w-32 font-mono text-sm" />
                  </td>
                </tr>
                <tr className="border-b border-slate-100 dark:border-slate-800/50">
                  <td className="p-3 font-medium text-slate-900 dark:text-slate-200">Level 2 (Strategy Hint)</td>
                  <td className="p-3">
                    <Select value={draft.reasoning_policy.level_2_effort} onChange={(event) => updateReasoningPolicy("level_2_effort", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200 min-w-[120px]">
                      <option value="none">None</option>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </Select>
                  </td>
                  <td className="p-3">
                    <Input type="number" min={1} value={draft.reasoning_policy.level_2_max_output_tokens} onChange={(event) => updateReasoningPolicy("level_2_max_output_tokens", Number(event.target.value))} className="w-32 font-mono text-sm" />
                  </td>
                </tr>
                <tr className="border-b border-slate-100 dark:border-slate-800/50">
                  <td className="p-3 font-medium text-slate-900 dark:text-slate-200">Level 3 (Guided Step-by-Step)</td>
                  <td className="p-3">
                    <Select value={draft.reasoning_policy.level_3_effort} onChange={(event) => updateReasoningPolicy("level_3_effort", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200 min-w-[120px]">
                      <option value="none">None</option>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </Select>
                  </td>
                  <td className="p-3">
                    <Input type="number" min={1} value={draft.reasoning_policy.level_3_max_output_tokens} onChange={(event) => updateReasoningPolicy("level_3_max_output_tokens", Number(event.target.value))} className="w-32 font-mono text-sm" />
                  </td>
                </tr>
                <tr className="border-b border-slate-100 dark:border-slate-800/50">
                  <td className="p-3 font-medium text-slate-900 dark:text-slate-200">Level 4 (Full Teaching Mode)</td>
                  <td className="p-3">
                    <Select value={draft.reasoning_policy.level_4_effort} onChange={(event) => updateReasoningPolicy("level_4_effort", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200 min-w-[120px]">
                      <option value="none">None</option>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </Select>
                  </td>
                  <td className="p-3">
                    <Input type="number" min={1} value={draft.reasoning_policy.level_4_max_output_tokens} onChange={(event) => updateReasoningPolicy("level_4_max_output_tokens", Number(event.target.value))} className="w-32 font-mono text-sm" />
                  </td>
                </tr>
                <tr>
                  <td className="p-3 font-medium text-slate-900 dark:text-slate-200">Control Generation</td>
                  <td className="p-3">
                    <Select value={draft.reasoning_policy.control_generation_effort || "high"} onChange={(event) => updateReasoningPolicy("control_generation_effort", event.target.value)} className="dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200 min-w-[120px]">
                      <option value="none">None</option>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </Select>
                  </td>
                  <td className="p-3">
                    <Input type="number" min={1} value={draft.reasoning_policy.control_generation_max_output_tokens || 1200} onChange={(event) => updateReasoningPolicy("control_generation_max_output_tokens", Number(event.target.value))} className="w-32 font-mono text-sm" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
