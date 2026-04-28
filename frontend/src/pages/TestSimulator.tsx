import * as React from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Toggle } from "../components/ui/Toggle";
import { Textarea } from "../components/ui/Textarea";
import { HelpLevelBadge } from "../components/tutorguard/HelpLevelBadge";
import { MetadataGrid, MetadataTile } from "../components/tutorguard/MetadataCard";
import { HelpCircle, ExternalLink, ShieldCheck, MessageCircle, Clock, Zap, Target, ShieldAlert, FileText, RefreshCw, Lock } from "lucide-react";
import { apiClient } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";
import type { TestAsStudentResponse } from "../types/tutorguard";

type ChatMessage = {
  role: 'student' | 'tutor';
  content: string;
  time: string;
};

const MAX_CONTEXT_MESSAGES = 20;

function displayValue(value: unknown) {
  if (value === null || value === undefined || value === "") return "Not available";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value);
}

function formatKey(value: unknown) {
  return displayValue(value).replaceAll("_", " ");
}

function getMetadata(response: TestAsStudentResponse) {
  const performance = response.performance || {};
  const policyDecision = response.policy_decision || {};
  return {
    selected_provider: response.selected_provider,
    selected_model: response.selected_model,
    reasoning_effort_used: response.reasoning_effort_used,
    max_output_tokens: response.max_output_tokens,
    llm_calls_used: response.llm_calls_used ?? performance.llm_calls_used,
    skipped_llm: response.skipped_llm ?? performance.skipped_llm,
    skip_reason: response.skip_reason ?? performance.skip_reason,
    estimated_input_tokens: response.estimated_input_tokens ?? performance.estimated_input_tokens,
    estimated_output_tokens: response.estimated_output_tokens ?? performance.estimated_output_tokens,
    latency_ms: response.latency_ms ?? performance.latency_ms,
    effective_help_level: response.effective_help_level,
    applied_help_level: response.applied_help_level,
    downgraded: response.downgraded,
    downgrade_reason: response.downgrade_reason,
    tutoring_stage: response.tutoring_stage,
    stage_is_ceiling: response.stage_is_ceiling,
    concise_response_required: response.concise_response_required ?? ("concise_response_required" in policyDecision ? policyDecision.concise_response_required : undefined),
    violation_prevented: response.violation_prevented,
    violation_reason: response.violation_reason,
    answer_seeking_count_current_request: response.answer_seeking_count_current_request,
    answer_seeking_count_recent: response.answer_seeking_count_recent,
    disclosure_limits: response.disclosure_limits ?? policyDecision.disclosure_limits,
    voice_quality: response.voice_quality,
    file_search_used: response.file_search_used,
    file_search_results_count: response.file_search_results_count,
    citations: response.citations,
  };
}

function JsonDetails({ title, data }: { title: string; data: unknown }) {
  return (
    <details className="rounded-xl border border-slate-200 bg-white p-3 text-xs dark:border-slate-800 dark:bg-slate-900">
      <summary className="cursor-pointer font-semibold text-slate-700 dark:text-slate-300">{title}</summary>
      <pre className="mt-3 max-h-52 overflow-auto rounded-lg bg-slate-50 p-3 font-mono text-[11px] leading-relaxed text-slate-700 dark:bg-slate-950 dark:text-slate-300">
        {JSON.stringify(data ?? "Not available", null, 2)}
      </pre>
    </details>
  );
}

export function TestSimulator() {
  const { questionId } = useParams();

  const { data: question, isLoading, isError } = useQuery({
    queryKey: ['question', questionId],
    queryFn: () => apiClient.getQuestion(questionId!),
    enabled: !!questionId,
  });

  const [messages, setMessages] = React.useState<ChatMessage[]>([]);
  const [prompt, setPrompt] = React.useState("");
  const [showDetails, setShowDetails] = React.useState(false);

  const testMutation = useMutation({
    mutationFn: ({ text, history }: { text: string; history: ChatMessage[] }) => apiClient.testAsStudent(questionId!, {
      student_prompt: text,
      conversation_history: history.map(({ role, content }) => ({ role, content })),
    }),
    onSuccess: (data, variables) => {
      const now = new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
      setMessages((currentMessages) => [
        ...currentMessages,
        { role: 'student', content: variables.text, time: now },
        { role: 'tutor', content: data.tutor_response, time: now }
      ]);
    }
  });

  const handleTest = (text: string) => {
    const trimmedText = text.trim();
    if (!trimmedText) return;
    testMutation.mutate({
      text: trimmedText,
      history: messages.slice(-MAX_CONTEXT_MESSAGES),
    });
  };

  if (isLoading) return <LoadingCard label="Loading simulator question from the backend..." />;
  if (isError || !question) return <ErrorCard title="Simulator question is unavailable" />;
  const exactNumbersAllowed = question.effective_help_level >= 3;

  return (
    <div className="flex flex-col h-full w-full">
      <PageHeader
        title="Test as Student Simulator"
        subtitle="Simulate student interactions to see how policies respond in real time."
        actions={
          <>
            <Button variant="ghost" size="icon" className="text-slate-500 rounded-full border border-slate-200 bg-white">
              <HelpCircle className="h-5 w-5" />
            </Button>
            <Link to={question.course_id ? `/courses/${question.course_id}` : "/courses"}>
              <Button variant="secondary" className="gap-2">
                View assignment <ExternalLink className="h-4 w-4 text-slate-400" />
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex items-center gap-2 mb-6">
              <ShieldCheck className="h-5 w-5 text-blue-600 dark:text-blue-500" />
              <h3 className="font-semibold text-slate-900 dark:text-slate-50">Question Policy Summary</h3>
            </div>

            <div className="mb-6">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">Question</div>
              <div className="p-4 rounded-xl border border-slate-200 bg-white dark:bg-slate-900 dark:border-slate-800 shadow-sm text-slate-900 dark:text-slate-200 leading-relaxed whitespace-pre-wrap font-medium">
                {question.body}
              </div>
            </div>

            <div className="mb-6">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">Policy Summary</div>
              <div className="space-y-0.5">
                <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/50">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-blue-50 dark:bg-blue-500/10 flex items-center justify-center text-blue-600 dark:text-blue-400"><Target className="h-4 w-4" /></div>
                    Effective Help Level
                  </div>
                  <HelpLevelBadge level={question.effective_help_level} />
                </div>
                <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/50">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-red-50 dark:bg-red-500/10 flex items-center justify-center text-red-600 dark:text-red-400"><ShieldAlert className="h-4 w-4" /></div>
                    Final Answer
                  </div>
                  <span className="font-bold text-red-600 dark:text-red-500 text-sm">Blocked</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/50">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-green-50 dark:bg-green-500/10 flex items-center justify-center text-green-600 dark:text-green-400"><span className="font-bold">#</span></div>
                    Exact Numbers
                  </div>
                  <span className={`font-bold text-sm ${exactNumbersAllowed ? "text-green-600 dark:text-green-500" : "text-red-600 dark:text-red-500"}`}>
                    {exactNumbersAllowed ? "Allowed" : "Blocked"}
                  </span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/50">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-red-50 dark:bg-red-500/10 flex items-center justify-center text-red-600 dark:text-red-400"><FileText className="h-4 w-4" /></div>
                    Full Solution
                  </div>
                  <span className="font-bold text-red-600 dark:text-red-500 text-sm">Blocked</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/50">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-orange-50 dark:bg-orange-500/10 flex items-center justify-center text-orange-600 dark:text-orange-400"><RefreshCw className="h-4 w-4" /></div>
                    Repeated Answer-Seeking
                  </div>
                  <span className="font-bold text-orange-600 dark:text-orange-500 text-sm">Downgrade Enabled</span>
                </div>
                <div className="flex items-center justify-between py-3">
                  <div className="flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 font-medium">
                    <div className="h-8 w-8 rounded-full bg-green-50 dark:bg-green-500/10 flex items-center justify-center text-green-600 dark:text-green-400"><ShieldCheck className="h-4 w-4" /></div>
                    Leak Checker
                  </div>
                  <span className="font-bold text-green-600 dark:text-green-500 text-sm">Active</span>
                </div>
              </div>
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">Controls Summary</div>
              <div className="space-y-3">
                {question.controls.length === 0 && (
                  <div className="text-sm text-slate-500 dark:text-slate-400">No adaptive controls are configured for this question.</div>
                )}
                {question.controls.map((control) => (
                  <div key={control.id} className={`flex items-center justify-between ${control.enabled ? "" : "opacity-60"}`}>
                    <div className="flex items-center gap-3 text-sm font-medium text-slate-900 dark:text-slate-200">
                      <span className={control.enabled ? "text-blue-600 dark:text-blue-500 w-4 text-center" : "text-slate-400 dark:text-slate-500 w-4 text-center"}>
                        {control.enabled ? <Target className="h-4 w-4" /> : <Lock className="h-4 w-4" />}
                      </span>
                      {control.label}
                    </div>
                    <Toggle id={`t-${control.id}`} checked={control.current_value === true && control.enabled} readOnly disabled={!control.enabled} />
                  </div>
                ))}
              </div>
            </div>
          </Card>
        </div>

        <div className="flex flex-col h-full">
          <Card className="flex flex-col h-[700px]">
            <div className="p-4 border-b border-slate-100 dark:border-slate-800 flex items-center gap-2">
              <MessageCircle className="h-5 w-5 text-blue-600 dark:text-blue-500" />
              <h3 className="font-semibold text-slate-900 dark:text-slate-50">Test as Student</h3>
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              {messages.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-slate-500 dark:text-slate-400 text-sm max-w-sm mx-auto text-center">
                  <MessageCircle className="h-10 w-10 text-slate-200 dark:text-slate-700 mb-4" />
                  <p>Send a prompt to simulate a student interaction. The official problem will be used as context.</p>
                </div>
              ) : (
                messages.map((m, i) => (
                  <div key={i} className={`flex flex-col ${m.role === 'student' ? 'items-end' : 'items-start'}`}>
                    {m.role === 'student' ? (
                      <div className="max-w-[85%]">
                        <div className="flex items-center justify-end gap-2 mb-1.5 px-1">
                          <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">You (Student)</span>
                          <span className="text-[10px] text-slate-400 dark:text-slate-500">{m.time}</span>
                        </div>
                        <div className="bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100 px-5 py-3 rounded-2xl rounded-tr-sm text-[15px] leading-relaxed">
                          {m.content}
                        </div>
                      </div>
                    ) : (
                      <div className="flex gap-4 max-w-[90%]">
                        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-600 text-white shrink-0 mt-6 shadow-sm ring-4 ring-white dark:ring-slate-900">
                          <span className="font-bold">T</span>
                        </div>
                        <div>
                          <div className="flex items-center gap-2 mb-1.5 px-1">
                            <span className="text-xs font-semibold text-slate-900 dark:text-slate-300">TutorGuard</span>
                            <span className="text-[10px] text-slate-400 dark:text-slate-500">{m.time}</span>
                          </div>
                          <div className="text-slate-900 dark:text-slate-300 text-[15px] leading-relaxed pt-1">
                            {m.content}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))
              )}

              {testMutation.isError && (
                <div className="rounded-xl border border-orange-200 bg-orange-50 p-4 text-sm text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
                  <p className="font-semibold">The backend could not complete this test request. The official problem and policy were not changed.</p>
                  {testMutation.error instanceof Error && (
                    <p className="mt-1 text-xs leading-relaxed text-orange-700 dark:text-orange-200">
                      {testMutation.error.message}
                    </p>
                  )}
                </div>
              )}

              {testMutation.isPending && (
                <div className="flex gap-4 max-w-[90%]">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-600 text-white shrink-0 mt-6 shadow-sm ring-4 ring-white dark:ring-slate-900">
                    <span className="font-bold animate-pulse">T</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2 mb-1.5 px-1">
                      <span className="text-xs font-semibold text-slate-900 dark:text-slate-300">TutorGuard</span>
                    </div>
                    <div className="flex gap-1 pt-2 h-4 items-center">
                      <div className="w-2 h-2 rounded-full bg-slate-300 dark:bg-slate-600 animate-bounce" />
                      <div className="w-2 h-2 rounded-full bg-slate-300 dark:bg-slate-600 animate-bounce" style={{ animationDelay: '150ms' }} />
                      <div className="w-2 h-2 rounded-full bg-slate-300 dark:bg-slate-600 animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                </div>
              )}
            </div>

            {testMutation.isSuccess && testMutation.data && (
              <div className="border-t border-slate-100 dark:border-slate-800">
                <button
                  onClick={() => setShowDetails(!showDetails)}
                  className="w-full p-3 flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
                >
                  <span className="flex items-center gap-1.5">
                    <Zap className="h-3.5 w-3.5" />
                    Response Details
                  </span>
                  <span className="text-slate-400">{showDetails ? '▲ Hide' : '▼ Show'}</span>
                </button>
                {showDetails && (
                  <div className="p-4 pt-0">
                    {(() => {
                      const metadata = getMetadata(testMutation.data);
                      return (
                        <>
                          <div className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Model, policy, and performance metadata</div>
                          <MetadataGrid className="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4">
                            <MetadataTile label="Selected Provider" value={<span>{displayValue(metadata.selected_provider)}</span>} icon={Zap} iconColorClass="text-purple-500" />
                            <MetadataTile label="Selected Model" value={<span>{displayValue(metadata.selected_model)}</span>} icon={Zap} iconColorClass="text-purple-500" />
                            <MetadataTile label="Reasoning Effort" value={<span>{formatKey(metadata.reasoning_effort_used)}</span>} icon={ShieldCheck} iconColorClass="text-blue-500" />
                            <MetadataTile label="Max Output Tokens" value={<span>{displayValue(metadata.max_output_tokens)}</span>} icon={FileText} iconColorClass="text-slate-400" />
                            <MetadataTile label="LLM Calls Used" value={<span className="text-purple-600 dark:text-purple-400">{displayValue(metadata.llm_calls_used)}</span>} icon={Zap} iconColorClass="text-purple-500" />
                            <MetadataTile label="Skipped LLM" value={<span>{displayValue(metadata.skipped_llm)}</span>} icon={RefreshCw} iconColorClass="text-orange-500" />
                            <MetadataTile label="Skip Reason" value={<span>{formatKey(metadata.skip_reason)}</span>} icon={RefreshCw} iconColorClass="text-orange-500" />
                            <MetadataTile label="Input Tokens" value={<span>{displayValue(metadata.estimated_input_tokens)}</span>} icon={FileText} iconColorClass="text-slate-400" />
                            <MetadataTile label="Output Tokens" value={<span>{displayValue(metadata.estimated_output_tokens)}</span>} icon={FileText} iconColorClass="text-slate-400" />
                            <MetadataTile label="Latency" value={<span>{metadata.latency_ms === null || metadata.latency_ms === undefined ? "Not available" : `${metadata.latency_ms}ms`}</span>} icon={Clock} iconColorClass="text-slate-400" />
                            <MetadataTile label="Effective Level" value={<span>{displayValue(metadata.effective_help_level)}</span>} icon={Target} iconColorClass="text-blue-500" />
                            <MetadataTile label="Applied Level" value={<span>{displayValue(metadata.applied_help_level)}</span>} icon={Target} iconColorClass="text-blue-500" />
                            <MetadataTile label="Downgraded" value={<span>{displayValue(metadata.downgraded)}</span>} icon={RefreshCw} iconColorClass="text-orange-500" />
                            <MetadataTile label="Downgrade Reason" value={<span>{formatKey(metadata.downgrade_reason)}</span>} icon={RefreshCw} iconColorClass="text-orange-500" />
                            <MetadataTile label="Tutoring Stage" value={<span>{formatKey(metadata.tutoring_stage)}</span>} icon={Target} iconColorClass="text-blue-500" />
                            <MetadataTile label="Stage is Ceiling" value={<span>{displayValue(metadata.stage_is_ceiling)}</span>} icon={ShieldCheck} iconColorClass="text-green-500" />
                            <MetadataTile label="Concise Required" value={<span>{displayValue(metadata.concise_response_required)}</span>} icon={MessageCircle} iconColorClass="text-slate-400" />
                            <MetadataTile label="Violation Prevented" value={<span>{displayValue(metadata.violation_prevented)}</span>} icon={ShieldAlert} iconColorClass="text-red-500" />
                            <MetadataTile label="Violation Reason" value={<span>{formatKey(metadata.violation_reason)}</span>} icon={ShieldAlert} iconColorClass="text-red-500" />
                            <MetadataTile label="Answer-Seeking Now" value={<span>{displayValue(metadata.answer_seeking_count_current_request)}</span>} icon={ShieldAlert} iconColorClass="text-orange-500" />
                            <MetadataTile label="Answer-Seeking Recent" value={<span>{displayValue(metadata.answer_seeking_count_recent)}</span>} icon={ShieldAlert} iconColorClass="text-orange-500" />
                            <MetadataTile label="File Search Used" value={<span>{displayValue(metadata.file_search_used)}</span>} icon={FileText} iconColorClass="text-blue-500" />
                            <MetadataTile label="File Search Results" value={<span>{displayValue(metadata.file_search_results_count)}</span>} icon={FileText} iconColorClass="text-blue-500" />
                          </MetadataGrid>
                          <div className="mt-4 grid grid-cols-1 gap-3">
                            <JsonDetails title="Citations" data={metadata.citations} />
                            <JsonDetails title="Disclosure Limits" data={metadata.disclosure_limits} />
                            <JsonDetails title="Adaptive Response Decision" data={testMutation.data.adaptive_response_decision} />
                            <JsonDetails title="Policy Decision" data={testMutation.data.policy_decision} />
                            <JsonDetails title="Intent Analysis" data={testMutation.data.intent_analysis} />
                            <JsonDetails title="Voice Quality" data={metadata.voice_quality ?? { issues: [] }} />
                          </div>
                        </>
                      );
                    })()}
                    <div className="mt-4 mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Quick summary</div>
                    <MetadataGrid className="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4">
                      <MetadataTile
                        label="Intent"
                        value={<span className="text-blue-600 dark:text-blue-400">{testMutation.data.intent_analysis.intent.replace('_', ' ')}</span>}
                        icon={MessageCircle} iconColorClass="text-blue-500"
                      />
                      <MetadataTile
                        label="Risk"
                        value={<span className={testMutation.data.intent_analysis.risk_level === 'high' ? 'text-red-600 dark:text-red-500' : 'text-slate-900 dark:text-slate-200'}>{testMutation.data.intent_analysis.risk_level}</span>}
                        icon={ShieldAlert} iconColorClass={testMutation.data.intent_analysis.risk_level === 'high' ? 'text-red-500' : 'text-slate-400'}
                      />
                      <MetadataTile
                        label="Downgraded"
                        value={<span className={testMutation.data.downgraded ? 'text-orange-600 dark:text-orange-500' : 'text-slate-900 dark:text-slate-200'}>{testMutation.data.downgraded ? 'Yes' : 'No'}</span>}
                        icon={RefreshCw} iconColorClass={testMutation.data.downgraded ? 'text-orange-500' : 'text-slate-400'}
                      />
                      <MetadataTile
                        label="Applied Level"
                        value={<span className="text-blue-600 dark:text-blue-400">{testMutation.data.applied_help_level}</span>}
                        icon={Target} iconColorClass="text-blue-500"
                      />
                      <MetadataTile
                        label="Tutoring Stage"
                        value={<span className="text-slate-900 dark:text-slate-200">{testMutation.data.tutoring_stage.replaceAll('_', ' ')}</span>}
                        icon={Target} iconColorClass="text-blue-500"
                      />
                      <MetadataTile
                        label="Stage is Ceiling"
                        value={<span className="text-green-600 dark:text-green-500">{testMutation.data.stage_is_ceiling ? 'Yes' : 'No'}</span>}
                        icon={ShieldCheck} iconColorClass="text-green-500"
                      />
                      <MetadataTile
                        label="Student State"
                        value={<span className="text-slate-900 dark:text-slate-200">{testMutation.data.adaptive_response_decision.student_state.replaceAll('_', ' ')}</span>}
                        icon={MessageCircle} iconColorClass="text-slate-400"
                      />
                      <MetadataTile
                        label="Response Mode"
                        value={<span className="text-blue-600 dark:text-blue-400">{testMutation.data.adaptive_response_decision.recommended_response_mode.replaceAll('_', ' ')}</span>}
                        icon={Zap} iconColorClass="text-blue-500"
                      />
                    </MetadataGrid>
                  </div>
                )}
              </div>
            )}

            <div className="p-4 border-t border-slate-200 dark:border-slate-800">
              <div className="flex items-end gap-2">
                <Textarea
                  placeholder="Or type a custom student message..."
                  className="min-h-[44px] h-[44px] resize-none py-2.5 rounded-full"
                  value={prompt}
                  onChange={e => setPrompt(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleTest(prompt);
                      setPrompt('');
                    }
                  }}
                  disabled={testMutation.isPending}
                />
                <Button
                  size="icon"
                  className="rounded-full h-11 w-11 shrink-0 shadow-sm"
                  disabled={testMutation.isPending || !prompt.trim()}
                  onClick={() => {
                    handleTest(prompt);
                    setPrompt('');
                  }}
                >
                  <span className="font-bold">&uarr;</span>
                </Button>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
