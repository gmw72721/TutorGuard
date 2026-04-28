
import * as React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { BookOpen, Calendar, ClipboardList, HelpCircle, AlertTriangle, Plus } from "lucide-react";
import { apiClient } from "../lib/apiClient";
import { EmptyState, ErrorCard, LoadingCard } from "../components/ui/AsyncState";

export function Courses() {
  const queryClient = useQueryClient();
  const { data: courses, isLoading, isError } = useQuery({
    queryKey: ['courses'],
    queryFn: apiClient.getCourses
  });
  const [isCreateOpen, setIsCreateOpen] = React.useState(false);
  const [title, setTitle] = React.useState("");
  const [courseCode, setCourseCode] = React.useState("");
  const [term, setTerm] = React.useState("");
  const [description, setDescription] = React.useState("");

  const createCourse = useMutation({
    mutationFn: apiClient.createCourse,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['courses'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      setIsCreateOpen(false);
      setTitle("");
      setCourseCode("");
      setTerm("");
      setDescription("");
    },
  });

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!title.trim() || !courseCode.trim() || !term.trim()) return;
    createCourse.mutate({
      title: title.trim(),
      course_code: courseCode.trim(),
      term: term.trim(),
      description: description.trim() || null,
    });
  };

  return (
    <div className="flex flex-col h-full w-full">
      <PageHeader 
        title="Courses" 
        subtitle="Configure course-level AI tutoring and assignments."
        actions={
          <Button variant="primary" className="gap-2" onClick={() => setIsCreateOpen(true)}>
            <Plus className="h-4 w-4" /> Add Course
          </Button>
        }
      />

      {isLoading && <LoadingCard label="Loading courses from the backend..." />}
      {isError && <ErrorCard title="Courses are unavailable" />}
      {!isLoading && !isError && courses?.length === 0 && (
        <EmptyState title="No courses yet" message="Create or seed a course to start configuring TutorGuard." />
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {courses?.map(course => (
          <Link key={course.id} to={`/courses/${course.id}`} className="block group">
            <Card className="h-full flex flex-col p-6 transition-colors group-hover:border-blue-300 dark:group-hover:border-blue-500 group-hover:shadow-md">
              <div className="flex items-start justify-between mb-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-400">
                  <BookOpen className="h-6 w-6" />
                </div>
                {course.warning_count > 0 && (
                  <Badge variant="orange" className="flex items-center gap-1">
                    <AlertTriangle className="h-3 w-3" />
                    {course.warning_count} Warnings
                  </Badge>
                )}
              </div>
              
              <h3 className="text-xl font-bold text-slate-900 mb-1 group-hover:text-blue-700 transition-colors dark:text-slate-50 dark:group-hover:text-blue-400">
                {course.title}
              </h3>
              <div className="flex items-center text-sm text-slate-500 mb-6 dark:text-slate-400">
                <Calendar className="h-4 w-4 mr-1.5" />
                {course.term_label || "No term set"}
              </div>
              
              <div className="mt-auto pt-4 border-t border-slate-100 flex gap-4 text-sm text-slate-600 dark:border-slate-800 dark:text-slate-400">
                <div className="flex items-center gap-1.5">
                  <ClipboardList className="h-4 w-4 text-slate-400" />
                  <span className="font-medium text-slate-900 dark:text-slate-200">{course.assignment_count}</span> assignments
                </div>
                <div className="flex items-center gap-1.5">
                  <HelpCircle className="h-4 w-4 text-slate-400" />
                  <span className="font-medium text-slate-900 dark:text-slate-200">{course.question_count}</span> questions
                </div>
              </div>
            </Card>
          </Link>
        ))}
      </div>

      <Modal
        open={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add Course"
        description="Create a course shell for assignments, questions, and tutoring policy."
      >
        <form onSubmit={handleSubmit} className="space-y-5 px-6 py-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Course Title
              </label>
              <Input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Calculus I"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Course Code
              </label>
              <Input
                value={courseCode}
                onChange={(event) => setCourseCode(event.target.value)}
                placeholder="MATH-101"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Term
              </label>
              <Input
                value={term}
                onChange={(event) => setTerm(event.target.value)}
                placeholder="Fall 2026"
                required
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Description
              </label>
              <Input
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="Optional course notes"
              />
            </div>
          </div>

          {createCourse.isError && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Course creation failed. Check that the backend is running and try again.
            </div>
          )}

          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <Button type="button" variant="secondary" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={createCourse.isPending}>
              {createCourse.isPending ? "Creating..." : "Create Course"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
