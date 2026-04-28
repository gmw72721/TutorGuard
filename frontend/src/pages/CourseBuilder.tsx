import * as React from "react";
import { useParams, Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Select } from "../components/ui/Select";
import { Textarea } from "../components/ui/Textarea";
import { HelpLevelBadge } from "../components/tutorguard/HelpLevelBadge";
import {
  Calendar, ClipboardList, HelpCircle, AlertTriangle,
  Eye, MoreVertical, Settings
} from "lucide-react";
import { apiClient, apiRuntime } from "../lib/apiClient";
import type { Assignment, HelpLevel } from "../types/tutorguard";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";

export function CourseBuilder() {
  const { courseId } = useParams();
  const queryClient = useQueryClient();

  const { data: course, isLoading: courseLoading, isError: courseError } = useQuery({
    queryKey: ['course', courseId],
    queryFn: () => apiClient.getCourse(courseId!),
    enabled: !!courseId,
  });

  const { data: assignments, isLoading: assignmentsLoading, isError: assignmentsError } = useQuery({
    queryKey: ['assignments', courseId],
    queryFn: () => apiClient.getAssignments(courseId),
    enabled: !!courseId,
  });

  const [selectedAssignmentId, setSelectedAssignmentId] = React.useState("");
  const activeAssignment = React.useMemo(
    () => assignments?.find((assignment) => assignment.id === selectedAssignmentId) || assignments?.[0],
    [assignments, selectedAssignmentId],
  );

  const [defaultLevelDraft, setDefaultLevelDraft] = React.useState<{ assignmentId: string; level: HelpLevel } | null>(null);
  const [isAssignmentOpen, setIsAssignmentOpen] = React.useState(false);
  const [assignmentTitle, setAssignmentTitle] = React.useState("");
  const [assignmentDescription, setAssignmentDescription] = React.useState("");
  const [assignmentHelpLevel, setAssignmentHelpLevel] = React.useState<HelpLevel>(2);
  const [isQuestionOpen, setIsQuestionOpen] = React.useState(false);
  const [questionTitle, setQuestionTitle] = React.useState("");
  const [questionBody, setQuestionBody] = React.useState("");
  const createAssignment = useMutation({
    mutationFn: apiClient.createAssignment,
    onSuccess: (assignment) => {
      setSelectedAssignmentId(assignment.id);
      queryClient.invalidateQueries({ queryKey: ['assignments', courseId] });
      queryClient.invalidateQueries({ queryKey: ['assignments'] });
      queryClient.invalidateQueries({ queryKey: ['course', courseId] });
      queryClient.invalidateQueries({ queryKey: ['courses'] });
      queryClient.invalidateQueries({ queryKey: ['dashboardData'] });
      setIsAssignmentOpen(false);
      setAssignmentTitle("");
      setAssignmentDescription("");
      setAssignmentHelpLevel(2);
    },
  });

  const createQuestion = useMutation({
    mutationFn: apiClient.createQuestion,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['questions', activeAssignment?.id] });
      queryClient.invalidateQueries({ queryKey: ['course', courseId] });
      queryClient.invalidateQueries({ queryKey: ['courses'] });
      queryClient.invalidateQueries({ queryKey: ['dashboardData'] });
      setIsQuestionOpen(false);
      setQuestionTitle("");
      setQuestionBody("");
    },
  });

  const saveAssignment = useMutation({
    mutationFn: ({ assignment, level }: { assignment: Assignment; level: HelpLevel }) => apiClient.updateAssignment(assignment.id, {
      title: assignment.title,
      description: assignment.description,
      default_help_level: level,
    }),
    onSuccess: (_saved, variables) => {
      setDefaultLevelDraft(null);
      queryClient.invalidateQueries({ queryKey: ['assignments', courseId] });
      queryClient.invalidateQueries({ queryKey: ['assignments'] });
      queryClient.invalidateQueries({ queryKey: ['assignment', variables.assignment.id] });
      queryClient.invalidateQueries({ queryKey: ['questions', variables.assignment.id] });
      queryClient.invalidateQueries({ queryKey: ['course', courseId] });
      queryClient.invalidateQueries({ queryKey: ['courses'] });
      queryClient.invalidateQueries({ queryKey: ['dashboardData'] });
    },
  });

  const handleCreateQuestion = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!activeAssignment || !questionTitle.trim() || !questionBody.trim()) return;
    createQuestion.mutate({
      assignment_id: activeAssignment.id,
      title: questionTitle.trim(),
      body: questionBody.trim(),
    });
  };

  const handleCreateAssignment = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!courseId || !assignmentTitle.trim()) return;
    createAssignment.mutate({
      course_id: courseId,
      title: assignmentTitle.trim(),
      description: assignmentDescription.trim() || null,
      default_help_level: assignmentHelpLevel,
    });
  };

  if (courseLoading) return <LoadingCard label="Loading course data from the backend..." />;
  if (courseError || !course) return <ErrorCard title="Course data is unavailable" />;

  return (
    <div className="flex flex-col h-full w-full pb-10">
      <PageHeader
        breadcrumb={`Courses / ${course.title}`}
        title={course.title}
        subtitle="Configure assignment-level AI help rules and question policies."
        actions={
          <>
            <Button variant="secondary" className="gap-2">
              <Eye className="h-4 w-4" /> Preview as Student
            </Button>
            <Button variant="primary" onClick={() => setIsAssignmentOpen(true)}>
              + Add Assignment
            </Button>
            <Button variant="secondary" size="icon">
              <MoreVertical className="h-5 w-5" />
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <Card className="p-4 flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600 shrink-0 dark:bg-blue-500/10 dark:text-blue-400">
            <Calendar className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-0.5 dark:text-slate-400">Term</div>
            <div className="text-xl font-bold text-slate-900 dark:text-slate-50">{course.term_label || "Unset"}</div>
          </div>
        </Card>
        <Card className="p-4 flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600 shrink-0 dark:bg-blue-500/10 dark:text-blue-400">
            <ClipboardList className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-0.5 dark:text-slate-400">Assignments</div>
            <div className="text-xl font-bold text-slate-900 dark:text-slate-50">{course.assignment_count}</div>
          </div>
        </Card>
        <Card className="p-4 flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600 shrink-0 dark:bg-blue-500/10 dark:text-blue-400">
            <HelpCircle className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-0.5 dark:text-slate-400">Questions</div>
            <div className="text-xl font-bold text-slate-900 dark:text-slate-50">{course.question_count}</div>
          </div>
        </Card>
        <Card className="p-4 flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-orange-50 text-orange-600 shrink-0 dark:bg-orange-500/10 dark:text-orange-400">
            <AlertTriangle className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-0.5 dark:text-slate-400">Policy Warnings</div>
            <div className="text-xl font-bold text-slate-900 dark:text-slate-50">{course.warning_count}</div>
          </div>
        </Card>
      </div>

      <div className="space-y-6">
        <Card className="p-6">
          <h2 className="text-sm font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Course Details</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5 dark:text-slate-300">Course Title</label>
              <Input defaultValue={course.title} className="font-bold text-lg" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5 dark:text-slate-300">Course Code</label>
                <Input defaultValue={course.course_code || ""} />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5 dark:text-slate-300">Term</label>
                <Input defaultValue={course.term_label || ""} />
              </div>
            </div>
          </div>
        </Card>

        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-slate-900 dark:text-slate-50">Assignments ({assignments?.length || 0})</h2>
          </div>

          {assignmentsLoading && <LoadingCard label="Loading assignments..." />}
          {assignmentsError && <ErrorCard title="Assignments could not be loaded" />}

          {!assignmentsLoading && !assignmentsError && assignments?.length === 0 && (
            <Card className="p-8 text-center">
              <ClipboardList className="h-10 w-10 text-slate-200 dark:text-slate-700 mx-auto mb-3" />
              <p className="text-sm text-slate-500 dark:text-slate-400">No assignments exist for this course yet. Click "+ Add Assignment" to create one.</p>
            </Card>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {assignments?.map((assignment) => {
              const displayedLevel =
                defaultLevelDraft?.assignmentId === assignment.id
                  ? defaultLevelDraft.level
                  : assignment.default_help_level;
              return (
                <Card key={assignment.id} className="h-full p-5 transition-colors hover:border-blue-300 dark:hover:border-blue-500 hover:shadow-md">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-400">
                        <ClipboardList className="h-5 w-5" />
                      </div>
                      <HelpLevelBadge level={displayedLevel} />
                    </div>
                    <Link to={`/assignments/${assignment.id}`} className="block">
                      <h3 className="text-base font-bold text-slate-900 dark:text-slate-50 hover:text-blue-700 dark:hover:text-blue-400 transition-colors mb-1">
                        {assignment.title}
                      </h3>
                    </Link>
                    {assignment.description && (
                      <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 mb-3">{assignment.description}</p>
                    )}
                    <div className="pt-3 mt-auto border-t border-slate-100 dark:border-slate-800 flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
                      <span className="flex items-center gap-1"><HelpCircle className="h-3.5 w-3.5" /> {assignment.question_count ?? '?'} questions</span>
                      <span className="flex items-center gap-1"><Settings className="h-3.5 w-3.5" /> Level {displayedLevel}</span>
                    </div>
                    <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-[1fr_auto]">
                      <Select
                        value={String(displayedLevel)}
                        onChange={(event) => setDefaultLevelDraft({
                          assignmentId: assignment.id,
                          level: Number(event.target.value) as HelpLevel,
                        })}
                        className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
                      >
                        <option value="1">Level 1</option>
                        <option value="2">Level 2</option>
                        <option value="3">Level 3</option>
                        <option value="4">Level 4</option>
                      </Select>
                      <Button
                        variant="secondary"
                        disabled={saveAssignment.isPending}
                        onClick={() => saveAssignment.mutate({ assignment, level: displayedLevel })}
                      >
                        {saveAssignment.isPending ? "Saving..." : "Save"}
                      </Button>
                    </div>
                  </Card>
              );
            })}
          </div>
          {(saveAssignment.isSuccess || saveAssignment.isError) && (
            <div className={`mt-4 rounded-xl border px-3 py-2 text-sm font-medium ${
              saveAssignment.isSuccess
                ? "border-green-200 bg-green-50 text-green-800 dark:border-green-900/60 dark:bg-green-950/30 dark:text-green-300"
                : "border-orange-200 bg-orange-50 text-orange-800 dark:border-orange-900/60 dark:bg-orange-950/30 dark:text-orange-300"
            }`}>
              {saveAssignment.isSuccess
                ? apiRuntime.isUsingDemoData() ? "Saved locally in demo mode." : "Assignment policy saved."
                : "Assignment save failed. If fallback is active, changes are local/demo only."}
            </div>
          )}
        </div>
      </div>




      <Modal
        open={isAssignmentOpen}
        onClose={() => setIsAssignmentOpen(false)}
        title="Add Assignment"
        description={`Create an assignment under ${course.title}.`}
      >
        <form onSubmit={handleCreateAssignment} className="space-y-5 px-6 py-5">
          <div className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Assignment Title
              </label>
              <Input
                value={assignmentTitle}
                onChange={(event) => setAssignmentTitle(event.target.value)}
                placeholder="Limits homework"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Description
              </label>
              <Textarea
                value={assignmentDescription}
                onChange={(event) => setAssignmentDescription(event.target.value)}
                placeholder="Optional assignment notes"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Default Help Level
              </label>
              <Select
                value={String(assignmentHelpLevel)}
                onChange={(event) => setAssignmentHelpLevel(Number(event.target.value) as HelpLevel)}
                className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
              >
                <option value="1">Level 1</option>
                <option value="2">Level 2</option>
                <option value="3">Level 3</option>
                <option value="4">Level 4</option>
              </Select>
            </div>
          </div>

          {createAssignment.isError && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Assignment creation failed. Check that the backend is running and try again.
            </div>
          )}

          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <Button type="button" variant="secondary" onClick={() => setIsAssignmentOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={createAssignment.isPending || !courseId}>
              {createAssignment.isPending ? "Creating..." : "Create Assignment"}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={isQuestionOpen}
        onClose={() => setIsQuestionOpen(false)}
        title="Add Question"
        description={activeAssignment ? `Add a question to ${activeAssignment.title}.` : "Create an assignment before adding questions."}
      >
        <form onSubmit={handleCreateQuestion} className="space-y-5 px-6 py-5">
          <div className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Question Title
              </label>
              <Input
                value={questionTitle}
                onChange={(event) => setQuestionTitle(event.target.value)}
                placeholder="Linear equation"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Question Body
              </label>
              <Textarea
                value={questionBody}
                onChange={(event) => setQuestionBody(event.target.value)}
                placeholder="Solve 2x + 4 = 10."
                className="min-h-[160px]"
                required
              />
            </div>
          </div>

          {createQuestion.isError && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Question creation failed. Check that the backend is running and try again.
            </div>
          )}

          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <Button type="button" variant="secondary" onClick={() => setIsQuestionOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={createQuestion.isPending || !activeAssignment}>
              {createQuestion.isPending ? "Creating..." : "Create Question"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
