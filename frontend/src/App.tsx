import { lazy, Suspense, type ReactNode } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';

const Dashboard = lazy(() => import('./pages/Dashboard').then((module) => ({ default: module.Dashboard })));
const Courses = lazy(() => import('./pages/Courses').then((module) => ({ default: module.Courses })));
const CourseBuilder = lazy(() => import('./pages/CourseBuilder').then((module) => ({ default: module.CourseBuilder })));
const AssignmentDetail = lazy(() => import('./pages/AssignmentDetail').then((module) => ({ default: module.AssignmentDetail })));
const QuestionPolicyEditor = lazy(() => import('./pages/QuestionPolicyEditor').then((module) => ({ default: module.QuestionPolicyEditor })));
const TestSimulator = lazy(() => import('./pages/TestSimulator').then((module) => ({ default: module.TestSimulator })));
const Materials = lazy(() => import('./pages/Materials').then((module) => ({ default: module.Materials })));
const Interactions = lazy(() => import('./pages/Interactions').then((module) => ({ default: module.Interactions })));
const Analytics = lazy(() => import('./pages/Analytics').then((module) => ({ default: module.Analytics })));
const ModelSettings = lazy(() => import('./pages/ModelSettings').then((module) => ({ default: module.ModelSettings })));

function LazyPage({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">Loading page...</div>}>
      {children}
    </Suspense>
  );
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<AppShell />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<LazyPage><Dashboard /></LazyPage>} />
        
        <Route path="courses" element={<LazyPage><Courses /></LazyPage>} />
        <Route path="courses/:courseId" element={<LazyPage><CourseBuilder /></LazyPage>} />
        
        <Route path="assignments" element={<Navigate to="/courses" replace />} />
        <Route path="assignments/:assignmentId" element={<LazyPage><AssignmentDetail /></LazyPage>} />
        
        <Route path="questions/:questionId" element={<LazyPage><QuestionPolicyEditor /></LazyPage>} />
        <Route path="questions/:questionId/test" element={<LazyPage><TestSimulator /></LazyPage>} />
        
        <Route path="materials" element={<LazyPage><Materials /></LazyPage>} />
        <Route path="interactions" element={<LazyPage><Interactions /></LazyPage>} />
        <Route path="analytics" element={<LazyPage><Analytics /></LazyPage>} />
        <Route path="settings/models" element={<LazyPage><ModelSettings /></LazyPage>} />
      </Route>
    </Routes>
  );
}

export default App;
