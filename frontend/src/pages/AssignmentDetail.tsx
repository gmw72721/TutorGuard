import * as React from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, ClipboardList, ExternalLink, Plus, Save, ShieldCheck, Target, User } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Textarea } from "../components/ui/Textarea";
import { HelpLevelSelector } from "../components/tutorguard/HelpLevelSelector";
import { HelpLevelBadge } from "../components/tutorguard/HelpLevelBadge";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";
import { apiClient, apiRuntime } from "../lib/apiClient";
import type { HelpLevel } from "../types/tutorguard";

export function AssignmentDetail() {
  const { assignmentId } = useParams();
  const queryClient = useQueryClient();
  const [draft, setDraft] = React.useState<{
    assignmentId: string;
    title: string;
    description: string;
    defaultHelpLevel: HelpLevel;
  } | null>(null);
  const [isQuestionOpen, setIsQuestionOpen] = React.useState(false);
  const [questionTitle, setQuestionTitle] = React.useState("");
  const [questionBody, setQuestionBody] = React.useState("");

  const { data: assignment, isLoading: assignmentLoading, isError: assignmentError } = useQuery({
    queryKey: ["assignment", assignmentId],
    queryFn: () => apiClient.getAssignment(assignmentId!),
    enabled: !!assignmentId,
  });

  const { data: course } = useQuery({
    queryKey: ["course", assignment?.course_id],
    queryFn: () => apiClient.getCourse(assignment!.course_id),
    enabled: !!assignment?.course_id,
  });

  const { data: questions = [], isLoading: questionsLoading, isError: questionsError } = useQuery({
    queryKey: ["questions", assignmentId],
    queryFn: () => apiClient.getQuestions(assignmentId!),
    enabled: !!assignmentId,
  });

  if (assignment && draft?.assignmentId !== assignment.id) {
    setDraft({
      assignmentId: assignment.id,
      title: assignment.title,
      description: assignment.description || "",
      defaultHelpLevel: assignment.default_help_level,
    });
  }

  const saveAssignment = useMutation({
    mutationFn: () => apiClient.updateAssignment(assignmentId!, {
      title: title.trim() || assignment?.title || "",
      description: description.trim() || null,
      default_help_level: defaultHelpLevel,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["assignment", assignmentId] });
      queryClient.invalidateQueries({ queryKey: ["assignments"] });
      queryClient.invalidateQueries({ queryKey: ["assignments", assignment?.course_id] });
      queryClient.invalidateQueries({ queryKey: ["questions", assignmentId] });
      queryClient.invalidateQueries({ queryKey: ["course", assignment?.course_id] });
      queryClient.invalidateQueries({ queryKey: ["courses"] });
    },
  });

  const createQuestion = useMutation({
    mutationFn: apiClient.createQuestion,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["questions", assignmentId] });
      queryClient.invalidateQueries({ queryKey: ["assignment", assignmentId] });
      setIsQuestionOpen(false);
      setQuestionTitle("");
      setQuestionBody("");
    },
  });

  const handleCreateQuestion = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!assignmentId || !questionTitle.trim() || !questionBody.trim()) return;
    createQuestion.mutate({
      assignment_id: assignmentId,
      title: questionTitle.trim(),
      body: questionBody.trim(),
    });
  };

  const controlsCount = questions.reduce((total, question) => total + question.controls.length, 0);
  const warningCount = questions.reduce((total, question) => total + question.warnings.length, 0);
  const selectedQuestion = questions[0];

  if (assignmentLoading) return <LoadingCard label="Loading assignment data..." />;
  if (assignmentError || !assignment) return <ErrorCard title="Assignment data is unavailable" />;

  const title = draft?.title ?? assignment.title;
  const description = draft?.description ?? assignment.description ?? "";
  const defaultHelpLevel = draft?.defaultHelpLevel ?? assignment.default_help_level;

  return (
    <div className="flex flex-col h-full w-full pb-10">
      <PageHeader
        breadcrumb={`Courses / ${course?.title || "Course"} / ${assignment.title}`}
        title="Assignment Detail"
        subtitle="Edit the assignment default policy and inspect question-level controls."
        actions={
          <>
            <Button variant="primary" className="gap-2" onClick={() => setIsQuestionOpen(true)}>
              <Plus className="h-4 w-4" /> Add Question
            </Button>
            <Button variant="secondary" className="gap-2" onClick={() => saveAssignment.mutate()} disabled={saveAssignment.isPending}>
              <Save className="h-4 w-4" /> {saveAssignment.isPending ? "Saving..." : "Save Assignment Policy"}
            </Button>
            <Link to={course ? `/courses/${course.id}` : "/courses"}>
              <Button variant="secondary" className="gap-2">
                View Course <ExternalLink className="h-4 w-4" />
              </Button>
            </Link>
          </>
        }
      />

      {(saveAssignment.isSuccess || saveAssignment.isError) && (
        <div className={`mb-4 rounded-xl border px-4 py-3 text-sm font-medium ${
          saveAssignment.isSuccess
            ? "border-green-200 bg-green-50 text-green-800 dark:border-green-900/60 dark:bg-green-950/30 dark:text-green-300"
            : "border-orange-200 bg-orange-50 text-orange-800 dark:border-orange-900/60 dark:bg-orange-950/30 dark:text-orange-300"
        }`}>
          {saveAssignment.isSuccess
            ? apiRuntime.isUsingDemoData() ? "Saved locally in demo mode." : "Assignment policy saved."
            : "Assignment policy could not be saved. If demo fallback is active, changes were kept locally only."}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-6">
          <Card className="p-6">
            <div className="grid grid-cols-1 gap-5">
              <div>
                <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">Assignment Title</label>
                <Input
                  value={title}
                  onChange={(event) => setDraft((current) => current && { ...current, title: event.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">Description</label>
                <Textarea
                  value={description}
                  onChange={(event) => setDraft((current) => current && { ...current, description: event.target.value })}
                />
              </div>
              <div>
                <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
                  <Target className="h-4 w-4 text-blue-600 dark:text-blue-400" /> Default Help Level
                </div>
                <HelpLevelSelector
                  value={defaultHelpLevel}
                  onChange={(level) => setDraft((current) => current && { ...current, defaultHelpLevel: level })}
                />
              </div>
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 p-5 dark:border-slate-800">
              <div>
                <h2 className="font-bold text-slate-900 dark:text-slate-50">Questions</h2>
                <p className="text-sm text-slate-500 dark:text-slate-400">Question overrides remain respected when the assignment default changes.</p>
              </div>
              {selectedQuestion && (
                <Link to={`/questions/${selectedQuestion.id}/test`}>
                  <Button variant="secondary" className="gap-2">
                    <User className="h-4 w-4" /> Test selected question
                  </Button>
                </Link>
              )}
            </div>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-500 dark:border-slate-800 dark:bg-slate-800/50 dark:text-slate-400">
                <tr>
                  <th className="p-4 font-medium">Question</th>
                  <th className="p-4 font-medium">Effective Help</th>
                  <th className="p-4 font-medium">Controls</th>
                  <th className="p-4 font-medium">Warnings</th>
                  <th className="p-4 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {questionsLoading && <tr><td colSpan={5} className="p-8 text-center text-slate-500">Loading questions...</td></tr>}
                {questionsError && <tr><td colSpan={5} className="p-8 text-center text-orange-600">Questions could not be loaded.</td></tr>}
                {!questionsLoading && !questionsError && questions.length === 0 && (
                  <tr><td colSpan={5} className="p-8 text-center text-slate-500">No questions exist for this assignment yet.</td></tr>
                )}
                {questions.map((question) => (
                  <tr key={question.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50/70 dark:border-slate-800 dark:hover:bg-slate-800/50">
                    <td className="p-4">
                      <div className="font-semibold text-slate-900 dark:text-slate-200">{question.title}</div>
                      <div className="mt-1 line-clamp-1 text-xs text-slate-500 dark:text-slate-400">{question.body}</div>
                    </td>
                    <td className="p-4"><HelpLevelBadge level={question.override_help_level || defaultHelpLevel} /></td>
                    <td className="p-4 text-slate-600 dark:text-slate-400">{question.controls.length}</td>
                    <td className="p-4">
                      <Badge variant={question.warnings.length ? "orange" : "green"} size="sm">
                        {question.warnings.length}
                      </Badge>
                    </td>
                    <td className="p-4 text-right">
                      <Link to={`/questions/${question.id}`}>
                        <Button variant="ghost" size="sm">Edit Policy</Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="p-6">
            <h3 className="mb-5 font-semibold text-slate-900 dark:text-slate-50">Policy Summary</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400"><Target className="h-4 w-4" /> Default Help Level</span>
                <HelpLevelBadge level={defaultHelpLevel} />
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400"><ClipboardList className="h-4 w-4" /> Questions</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200">{questions.length}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400"><BookOpen className="h-4 w-4" /> Controls</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200">{controlsCount}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400"><AlertTriangle className="h-4 w-4" /> Warnings</span>
                <Badge variant={warningCount ? "orange" : "green"}>{warningCount}</Badge>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="mb-4 font-semibold text-slate-900 dark:text-slate-50">Controls & Warnings</h3>
            <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-800/50">
              <ShieldCheck className={`mt-0.5 h-5 w-5 ${warningCount ? "text-orange-500" : "text-green-600 dark:text-green-400"}`} />
              <p className="text-sm text-slate-700 dark:text-slate-300">
                {warningCount
                  ? `${warningCount} warning${warningCount === 1 ? "" : "s"} should be reviewed in the question policy editor.`
                  : "No stored policy warnings are currently reported for this assignment."}
              </p>
            </div>
          </Card>
        </div>
      </div>

      <Modal
        open={isQuestionOpen}
        onClose={() => setIsQuestionOpen(false)}
        title="Add Question"
        description={`Add a question to ${assignment.title}.`}
      >
        <form onSubmit={handleCreateQuestion} className="space-y-5 px-6 py-5">
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">Question Title</label>
            <Input value={questionTitle} onChange={(event) => setQuestionTitle(event.target.value)} required />
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">Question Body</label>
            <Textarea value={questionBody} onChange={(event) => setQuestionBody(event.target.value)} className="min-h-[150px]" required />
          </div>
          {createQuestion.isError && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Question creation failed. If demo fallback is active, try again after the local data finishes loading.
            </div>
          )}
          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <Button type="button" variant="secondary" onClick={() => setIsQuestionOpen(false)}>Cancel</Button>
            <Button type="submit" variant="primary" disabled={createQuestion.isPending}>
              {createQuestion.isPending ? "Creating..." : "Create Question"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
