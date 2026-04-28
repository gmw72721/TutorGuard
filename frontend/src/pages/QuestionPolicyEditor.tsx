import * as React from "react";
import { useParams, Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { PolicyWarningCard } from "../components/tutorguard/PolicyWarningCard";
import { ControlTable } from "../components/tutorguard/ControlTable";
import { Input } from "../components/ui/Input";
import { Textarea } from "../components/ui/Textarea";
import {
  HelpCircle, Clock, History, Save, User, RefreshCw, Search
} from "lucide-react";
import { apiClient, toUiControl } from "../lib/apiClient";
import { FileSearchPreviewModal } from "../components/tutorguard/FileSearchPreviewModal";
import type { AdaptiveControl, ApiQuestion, ControlGenerationResult, HelpLevel } from "../types/tutorguard";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";

function buildControlPolicy(
  questionControlPolicy: ApiQuestion["control_policy_json"],
  controls: AdaptiveControl[],
): ApiQuestion["control_policy_json"] {
  const editedControlsByKey = new Map(controls.map((control) => [control.control_key, control]));
  const storedControls = questionControlPolicy?.controls || [];

  return {
    ...questionControlPolicy,
    controls: storedControls.map((storedControl) => {
      const editedControl = editedControlsByKey.get(storedControl.key);
      if (!editedControl) return storedControl;

      return {
        ...storedControl,
        default_value: editedControl.current_value,
        enabled: editedControl.enabled,
      };
    }),
  };
}

export function QuestionPolicyEditor() {
  const { questionId } = useParams();
  const queryClient = useQueryClient();
  const [isPreviewOpen, setIsPreviewOpen] = React.useState(false);

  const { data: question, isLoading, isError } = useQuery({
    queryKey: ['question', questionId],
    queryFn: () => apiClient.getQuestion(questionId!),
    enabled: !!questionId,
  });

  const [editedControlsState, setEditedControlsState] = React.useState<{
    questionId: string | undefined;
    controls: AdaptiveControl[];
  } | null>(null);
  const [draftControlPolicyState, setDraftControlPolicyState] = React.useState<{
    questionId: string | undefined;
    controlPolicy: ApiQuestion["control_policy_json"];
    generation: ControlGenerationResult;
  } | null>(null);
  const editedControls = editedControlsState && editedControlsState.questionId === questionId
    ? editedControlsState.controls
    : null;
  const draftGeneration = draftControlPolicyState && draftControlPolicyState.questionId === questionId
    ? draftControlPolicyState.generation
    : null;
  const draftControlPolicy = draftControlPolicyState && draftControlPolicyState.questionId === questionId
    ? draftControlPolicyState.controlPolicy
    : null;
  const controls = editedControls || question?.controls || [];

  const handleToggle = (id: string, checked: boolean) => {
    setEditedControlsState({
      questionId,
      controls: controls.map(c => c.id === id ? { ...c, current_value: checked } : c),
    });
  };

  const [levelOverrideState, setLevelOverrideState] = React.useState<{
    questionId: string | undefined;
    level: HelpLevel;
  } | null>(null);
  const levelOverride = levelOverrideState && levelOverrideState.questionId === questionId
    ? levelOverrideState.level
    : null;
  const displayedLevelOverride = levelOverride ?? question?.effective_help_level ?? 3;
  const setQuestionLevelOverride = (level: HelpLevel) => setLevelOverrideState({ questionId, level });
  const titleRef = React.useRef<HTMLInputElement>(null);
  const bodyRef = React.useRef<HTMLTextAreaElement>(null);

  const saveMutation = useMutation({
    mutationFn: () => apiClient.saveQuestionPolicy(questionId!, {
      title: titleRef.current?.value || question?.title || "",
      body: bodyRef.current?.value || question?.body || "",
      help_level_override: displayedLevelOverride,
      control_policy_json: question
        ? buildControlPolicy(draftControlPolicy ?? question.control_policy_json, controls)
        : undefined,
      policy_warnings_json: draftControlPolicy?.policy_warnings ?? question?.policy_warnings_json,
      professor_notes: question?.professor_notes,
      detected_question_type: draftGeneration?.detected_question_type ?? question?.detected_question_type,
      detected_question_type_confidence: draftGeneration?.confidence ?? question?.detected_question_type_confidence,
      detected_skills_json: draftGeneration?.detected_skills ?? question?.detected_skills_json,
      likely_course_topics_json: draftGeneration?.likely_course_topics ?? question?.likely_course_topics_json,
    }),
    onSuccess: () => {
      setEditedControlsState(null);
      setDraftControlPolicyState(null);
      queryClient.invalidateQueries({ queryKey: ['question', questionId] });
    },
  });
  const generateControlsMutation = useMutation({
    mutationFn: (payload: { title: string; body: string }) =>
      apiClient.generateQuestionControls(questionId!, payload),
    onSuccess: (result) => {
      setDraftControlPolicyState({
        questionId,
        controlPolicy: {
          controls: result.controls,
          policy_warnings: result.policy_warnings,
        },
        generation: result,
      });
      setEditedControlsState({
        questionId,
        controls: result.controls.map(toUiControl),
      });
    },
  });

  const handleSave = () => saveMutation.mutate();

  if (isLoading) return <LoadingCard label="Loading question policy from the backend..." />;
  if (isError || !question) return <ErrorCard title="Question policy is unavailable" />;

  return (
    <div className="flex flex-col h-full w-full pb-20">
      <PageHeader
        breadcrumb={`Courses / ${question.course_title || "Course"} / ${question.assignment_title || "Assignment"}`}
        title="Question Policy Editor"
        subtitle="Define how the AI tutor can help with this question at each help level."
        actions={
          <Button variant="ghost" size="sm" className="gap-2 text-slate-500">
            <HelpCircle className="h-4 w-4" /> Help
          </Button>
        }
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 relative">
        <div className="xl:col-span-2 space-y-6">
          <Card className="p-6">
            <div className="mb-4">
              <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-1">Question Title</label>
              <Input ref={titleRef} defaultValue={question.title} className="font-bold text-lg" />
            </div>
            <div>
              <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-1">Question Body</label>
              <Textarea ref={bodyRef} defaultValue={question.body} className="min-h-[120px]" />
            </div>
          </Card>

          <div className="flex items-center gap-4 p-4 rounded-xl border border-slate-200 bg-white dark:bg-slate-900 dark:border-slate-800">
            <div className="flex-1">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-50">Effective Help Level</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Assignment default is <strong>Level {question.assignment_default_level}</strong></p>
            </div>
            <select
              value={displayedLevelOverride}
              onChange={(e) => setQuestionLevelOverride(Number(e.target.value) as HelpLevel)}
              className="w-64 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-200 text-sm font-semibold py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value={1}>Level 1 — Concept Reminder</option>
              <option value={2}>Level 2 — Strategy Hint</option>
              <option value={3}>Level 3 — Guided Step-by-Step</option>
              <option value={4}>Level 4 — Full Teaching Mode</option>
            </select>
          </div>
          <div>
            <div className="flex items-end justify-between mb-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                  Adaptive Controls <HelpCircle className="h-4 w-4 text-slate-400" />
                </h3>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                  Toggle the 3 to 10 capabilities the AI selected for this question.
                </p>
                <p className="mt-2 max-w-2xl text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                  Examples show allowed disclosure, not required wording. TutorGuard adapts phrasing and hint size to the student's attempt while staying inside policy.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  className="gap-2 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20"
                  disabled={generateControlsMutation.isPending}
                  onClick={() => generateControlsMutation.mutate({
                    title: titleRef.current?.value || question.title,
                    body: bodyRef.current?.value || question.body,
                  })}
                >
                  <RefreshCw className={`h-4 w-4 ${generateControlsMutation.isPending ? "animate-spin" : ""}`} />
                  {generateControlsMutation.isPending ? "Regenerating..." : "Regenerate Controls"}
                </Button>
                <Button variant="ghost" size="sm" className="gap-2 text-slate-600 dark:text-slate-400" onClick={() => setQuestionLevelOverride(question.assignment_default_level)}>
                  <History className="h-4 w-4" /> Reset to Assignment Default
                </Button>
              </div>
            </div>
            <ControlTable controls={controls} onControlToggle={handleToggle} />
          </div>

          <PolicyWarningCard warnings={question.warnings} />
          
          <Card className="p-6">
            <div className="flex items-start justify-between mb-2">
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                  Document Retrieval <Search className="h-4 w-4 text-slate-400" />
                </h3>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                  Test how OpenAI File Search will retrieve context for this question before the tutor answers.
                </p>
              </div>
              <Button variant="secondary" size="sm" onClick={() => setIsPreviewOpen(true)}>
                Preview File Search
              </Button>
            </div>
            <p className="text-xs text-slate-500 mt-2 italic">
              Note: Materials uploaded to the course with retrieval enabled will be searched. Blocked materials are filtered out before the LLM sees them.
            </p>
          </Card>
        </div>

        <div className="space-y-6">

          <Card className="p-6">
            <div className="flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400 mb-6 px-2">
              <Clock className="h-4 w-4" />
              <div>
                <div>Last saved</div>
                <div>2 minutes ago</div>
              </div>
            </div>

            <Button variant="secondary" className="w-full gap-2 text-slate-700 dark:text-slate-300">
              <History className="h-4 w-4" /> View Change History <span className="ml-auto text-slate-400">&rsaquo;</span>
            </Button>
          </Card>
        </div>
      </div>

      <div className="fixed bottom-0 left-0 right-0 z-20 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800 p-4 pl-[260px] shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">
        <div className="max-w-[1280px] mx-auto flex items-center gap-4 px-8">
          {saveMutation.isError && (
            <span className="text-sm font-medium text-orange-600">Save failed. Backend changes were not saved.</span>
          )}
          {saveMutation.isSuccess && (
            <span className="text-sm font-medium text-green-600">Saved.</span>
          )}
          <Button variant="primary" className="gap-2 px-8" onClick={handleSave} disabled={saveMutation.isPending}>
            <Save className="h-4 w-4" /> {saveMutation.isPending ? "Saving..." : "Save"}
          </Button>
          <Link to={`/questions/${questionId}/test`}>
            <Button variant="secondary" className="gap-2 border-slate-300 dark:border-slate-700 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 font-semibold px-6">
              <User className="h-4 w-4" /> Test as Student
            </Button>
          </Link>
        </div>
      </div>
      <FileSearchPreviewModal 
        questionId={questionId!} 
        open={isPreviewOpen} 
        onClose={() => setIsPreviewOpen(false)} 
      />
    </div>
  );
}
