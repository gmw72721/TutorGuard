import * as React from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Select } from "../components/ui/Select";
import { Textarea } from "../components/ui/Textarea";
import { apiClient } from "../lib/apiClient";
import type { Course, HelpLevel } from "../types/tutorguard";

interface DashboardCreateAssignmentModalProps {
  courses: Course[];
  open: boolean;
  onClose: () => void;
}

export function DashboardCreateAssignmentModal({
  courses,
  open,
  onClose,
}: DashboardCreateAssignmentModalProps) {
  const queryClient = useQueryClient();
  const [courseId, setCourseId] = React.useState("");
  const [title, setTitle] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [helpLevel, setHelpLevel] = React.useState<HelpLevel>(2);
  const selectedCourseId = courseId || courses[0]?.id || "";

  const createAssignment = useMutation({
    mutationFn: apiClient.createAssignment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboardData"] });
      queryClient.invalidateQueries({ queryKey: ["assignments"] });
      queryClient.invalidateQueries({ queryKey: ["courses"] });
      onClose();
      setTitle("");
      setDescription("");
      setHelpLevel(2);
    },
  });

  const handleCreateAssignment = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedCourseId || !title.trim()) return;
    createAssignment.mutate({
      course_id: selectedCourseId,
      title: title.trim(),
      description: description.trim() || null,
      default_help_level: helpLevel,
    });
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Create Assignment"
      description="Add an assignment under a course and set the default tutoring help level."
    >
      <form onSubmit={handleCreateAssignment} className="space-y-5 px-6 py-5">
        <div className="space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
              Course
            </label>
            <Select
              value={selectedCourseId}
              onChange={(event) => setCourseId(event.target.value)}
              disabled={!courses.length}
              className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
            >
              {courses.length ? (
                courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.title}
                  </option>
                ))
              ) : (
                <option value="">No courses available</option>
              )}
            </Select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
              Assignment Title
            </label>
            <Input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Limits homework"
              required
            />
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
              Description
            </label>
            <Textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Optional assignment notes"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
              Default Help Level
            </label>
            <Select
              value={String(helpLevel)}
              onChange={(event) => setHelpLevel(Number(event.target.value) as HelpLevel)}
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
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={createAssignment.isPending || !courses.length}>
            {createAssignment.isPending ? "Creating..." : "Create Assignment"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
