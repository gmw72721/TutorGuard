
import * as React from "react";
import { TopBar } from "../components/layout/TopBar";
import { StatCard } from "../components/tutorguard/StatCard";
import { PolicyHealthCard } from "../components/tutorguard/PolicyHealthCard";
import { Card } from "../components/ui/Card";

import { BookOpen, ClipboardList, HelpCircle, MessageCircle, ShieldAlert, Zap, Target, ShieldCheck, BarChart2 } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";

const DashboardCreateAssignmentModal = React.lazy(() =>
  import("./DashboardCreateAssignmentModal").then((module) => ({
    default: module.DashboardCreateAssignmentModal,
  }))
);

export function Dashboard() {
  const { data: courses = [], isLoading: coursesLoading, isError: coursesError } = useQuery({
    queryKey: ['courses'],
    queryFn: apiClient.getCourses
  });
  const { data: assignments = [], isLoading: assignmentsLoading, isError: assignmentsError } = useQuery({
    queryKey: ['assignments'],
    queryFn: () => apiClient.getAssignments()
  });
  const { data: interactions = [], isLoading: interactionsLoading, isError: interactionsError } = useQuery({
    queryKey: ['interactions', 'dashboard'],
    queryFn: () => apiClient.getInteractions(5)
  });
  const { data: analytics, isLoading: analyticsLoading, isError: analyticsError } = useQuery({
    queryKey: ['analytics'],
    queryFn: apiClient.getAnalytics
  });
  const isLoading = coursesLoading || assignmentsLoading;
  const isError = coursesError || assignmentsError || interactionsError || analyticsError;
  const assignmentCount = assignments.length;
  const questionCount = courses.reduce((total, course) => total + course.question_count, 0);
  const warningCount = courses.reduce((total, course) => total + course.warning_count, 0);
  const [isCreateOpen, setIsCreateOpen] = React.useState(false);

  return (
    <div className="flex flex-col h-full w-full">
      <TopBar
        greeting="Good afternoon, Professor"
        actions={
          <button
            className="flex h-10 items-center justify-center rounded-xl bg-blue-600 px-4 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            onClick={() => setIsCreateOpen(true)}
          >
            <span className="mr-2 text-lg leading-none">+</span> Create Assignment
          </button>
        }
      />

      <div className="mb-6 relative overflow-hidden rounded-2xl bg-white border border-slate-200 p-8 shadow-sm dark:bg-slate-900 dark:border-slate-800">
        <div className="relative z-10 max-w-2xl">
          <h1 className="text-4xl font-bold text-slate-900 mb-3 dark:text-slate-50">AI Homework Control Center</h1>
          <p className="text-lg text-slate-600 dark:text-slate-300">
            Configure safe AI tutoring by course, assignment, and question.
          </p>
        </div>
        <div className="absolute right-0 top-0 bottom-0 w-1/3 opacity-10 pointer-events-none">
          {/* Abstract shield background could go here */}
          <ShieldCheck className="w-full h-full text-blue-600 scale-150 translate-x-1/4" />
        </div>
      </div>

      {isLoading && <LoadingCard label="Loading dashboard data from the backend..." />}
      {isError && <ErrorCard title="Dashboard data is unavailable" />}

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-6 mt-6">
        <StatCard label="Active Courses" value={courses.length} icon={BookOpen} iconColorClass="text-blue-600 bg-blue-50 dark:text-blue-400 dark:bg-blue-500/10" linkText="View all" />
        <StatCard label="Assignments" value={assignmentCount} icon={ClipboardList} iconColorClass="text-purple-600 bg-purple-50 dark:text-purple-400 dark:bg-purple-500/10" linkText="View all" />
        <StatCard label="Questions Configured" value={questionCount} icon={HelpCircle} iconColorClass="text-cyan-600 bg-cyan-50 dark:text-cyan-400 dark:bg-cyan-500/10" linkText="View all" />
        <StatCard label="Answer-Seeking Attempts" value={analytics?.answer_seeking_attempts || 0} icon={MessageCircle} iconColorClass="text-orange-600 bg-orange-50 dark:text-orange-400 dark:bg-orange-500/10" linkText="View details" />
        <StatCard label="Policy Violations Prevented" value={analytics?.policy_leaks_prevented || 0} icon={ShieldAlert} iconColorClass="text-red-600 bg-red-50 dark:text-red-400 dark:bg-red-500/10" linkText="View details" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <PolicyHealthCard
          className="h-full"
          warningCount={warningCount}
          interactionCount={analytics?.total_interactions || 0}
          preventedCount={analytics?.policy_leaks_prevented || 0}
        />

        <Card className="p-6 h-full flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-slate-900 dark:text-slate-50">Recent Tutor Interactions</h3>
            <a href="#" className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center">
              View all <span className="ml-1 leading-none text-lg">&rarr;</span>
            </a>
          </div>
          <div className="space-y-4 flex-1">
            {interactions.length === 0 && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-800/50 dark:text-slate-400">
                {interactionsLoading ? "Loading recent interactions..." : "No interactions yet. Run Test as Student to create the first interaction log."}
              </div>
            )}
            {interactions.slice(0, 5).map((int, i) => (
              <div key={int.id || i} className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-100 text-slate-500 shrink-0 dark:bg-slate-800 dark:text-slate-400">
                  <HelpCircle className="h-4 w-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-slate-900 truncate dark:text-slate-200">
                    {int.question_title}
                  </div>
                  <div className="text-xs text-slate-500 truncate dark:text-slate-400">
                    {int.student_prompt}
                  </div>
                </div>
                <div className="shrink-0 flex flex-col items-end">
                  {int.violation_prevented ? (
                    <span className="text-[11px] font-bold text-red-600 uppercase tracking-wide">Blocked</span>
                  ) : int.downgraded ? (
                    <span className="text-[11px] font-bold text-orange-600 uppercase tracking-wide">Redirected</span>
                  ) : (
                    <span className="text-[11px] font-bold text-green-600 uppercase tracking-wide">Guided</span>
                  )}
                  <span className="text-xs text-slate-400 mt-0.5">
                    {new Date(int.created_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-6 h-full flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-slate-900 dark:text-slate-50">Most Difficult Questions</h3>
            <a href="#" className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center">
              View all <span className="ml-1 leading-none text-lg">&rarr;</span>
            </a>
          </div>
          <div className="space-y-5 flex-1">
            {(analytics?.difficult_questions || []).length === 0 && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-800/50 dark:text-slate-400">
                {analyticsLoading ? "Loading question difficulty..." : "Question difficulty appears after interaction data exists."}
              </div>
            )}
            {analytics?.difficult_questions?.map((q, i) => (
              <div key={i}>
                <div className="flex justify-between text-sm mb-1.5">
                  <span className="font-medium text-slate-700 truncate mr-2 dark:text-slate-300">{i + 1}. {q.title}</span>
                  <span className="text-blue-600 font-medium shrink-0">{q.attempts} attempts</span>
                </div>
                <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden dark:bg-slate-800">
                  <div
                    className="h-full rounded-full bg-blue-600"
                    style={{ width: `${Math.max(20, (q.attempts / 10) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <BarChart2 className="h-5 w-5 text-slate-400" />
            <h3 className="font-semibold text-slate-900 dark:text-slate-50">Efficiency Impact</h3>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="flex items-start gap-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-50 shrink-0 dark:bg-orange-500/10">
              <Zap className="h-5 w-5 text-orange-600 dark:text-orange-400" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 mb-1 dark:text-slate-200">Response Efficiency</div>
              <div className="text-sm text-slate-500 mb-2 dark:text-slate-400">Faster appropriate guidance</div>
              <div className="text-xl font-bold text-green-600 dark:text-green-500">{analytics?.llm_calls_saved_percent || 0}%</div>
            </div>
          </div>
          <div className="flex items-start gap-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-50 shrink-0 dark:bg-red-500/10">
              <Target className="h-5 w-5 text-red-600 dark:text-red-400" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 mb-1 dark:text-slate-200">Student Success Rate</div>
              <div className="text-sm text-slate-500 mb-2 dark:text-slate-400">Improved learning outcomes</div>
              <div className="text-xl font-bold text-green-600 dark:text-green-500">{analytics?.downgrades_applied || 0}</div>
            </div>
          </div>
          <div className="flex items-start gap-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 shrink-0 dark:bg-blue-500/10">
              <ShieldCheck className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            </div>
            <div className="flex-1">
              <div className="text-sm font-semibold text-slate-900 mb-1 dark:text-slate-200">Policy Adherence</div>
              <div className="text-sm text-slate-500 mb-2 dark:text-slate-400">High compliance rate</div>
              <div className="text-xl font-bold text-green-600 mb-2">{analytics?.policy_leaks_prevented || 0}</div>
            </div>
            <div className="shrink-0 pt-1">
              <a href="#" className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center">
                View full analytics <span className="ml-1 leading-none text-lg">&rarr;</span>
              </a>
            </div>
          </div>
        </div>
      </Card>

      {isCreateOpen && (
        <React.Suspense fallback={null}>
          <DashboardCreateAssignmentModal
            courses={courses}
            open={isCreateOpen}
            onClose={() => setIsCreateOpen(false)}
          />
        </React.Suspense>
      )}
    </div>
  );
}
