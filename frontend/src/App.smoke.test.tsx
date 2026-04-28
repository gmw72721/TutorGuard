import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import App from "./App";
import { ThemeProvider } from "./contexts/ThemeContext";

const courseId = "11111111-1111-4111-8111-111111111111";
const assignmentId = "22222222-2222-4222-8222-222222222222";
const questionId = "33333333-3333-4333-8333-333333333333";
const secondQuestionId = "33333333-3333-4333-8333-333333333334";

function renderRoute(path = "/dashboard") {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 0 },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider defaultTheme="light">
        <MemoryRouter initialEntries={[path]}>
          <App />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

describe("TutorGuard frontend smoke tests", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    cleanup();
  });

  it("renders the app shell and sidebar navigation", async () => {
    renderRoute();

    expect(await screen.findByText("TutorGuard")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Dashboard/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Courses/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Model Settings/i })).toBeInTheDocument();
  });

  it("renders the dashboard route with demo data", async () => {
    renderRoute("/dashboard");

    expect(await screen.findByText("AI Homework Control Center")).toBeInTheDocument();
    expect(screen.getAllByText(/Demo data active/i).length).toBeGreaterThan(0);
  });

  it("renders the courses route", async () => {
    renderRoute("/courses");

    expect(await screen.findByRole("heading", { name: "Courses" })).toBeInTheDocument();
    expect(await screen.findByText("Calculus I")).toBeInTheDocument();
  });

  it("renders course detail with demo assignments", async () => {
    renderRoute(`/courses/${courseId}`);

    expect(await screen.findByText("Assignments (2)")).toBeInTheDocument();
    expect(screen.getByText("Limits Homework")).toBeInTheDocument();
  });

  it("renders assignment detail without redirecting to courses", async () => {
    renderRoute(`/assignments/${assignmentId}`);

    expect(await screen.findByRole("heading", { name: "Assignment Detail" })).toBeInTheDocument();
    expect(screen.getByDisplayValue("Limits Homework")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Courses" })).not.toBeInTheDocument();
  });

  it("renders the question policy editor controls", async () => {
    renderRoute(`/questions/${questionId}`);

    expect(await screen.findByText("Question Policy Editor")).toBeInTheDocument();
    expect(screen.getByText("Adaptive Controls")).toBeInTheDocument();
    expect(screen.getByText("Explain General Concept")).toBeInTheDocument();
  });

  it("renders the test simulator", async () => {
    renderRoute(`/questions/${questionId}/test`);

    expect(await screen.findByText("Test as Student Simulator")).toBeInTheDocument();
    expect(screen.getByText("Question Policy Summary")).toBeInTheDocument();
  });

  it("shows simulator model, reasoning, and skip metadata when data exists", async () => {
    const user = userEvent.setup();
    renderRoute(`/questions/${questionId}/test`);

    const prompt = await screen.findByPlaceholderText("Or type a custom student message...");
    await user.type(prompt, "Can I get a hint?{enter}");
    await screen.findByText(/Strategy hint/i);
    await user.click(screen.getByRole("button", { name: /Response Details/i }));

    expect(await screen.findByText("Selected Model")).toBeInTheDocument();
    expect(screen.getByText("mock-tutor")).toBeInTheDocument();
    expect(screen.getByText("Reasoning Effort")).toBeInTheDocument();
    expect(screen.getByText("Skipped LLM")).toBeInTheDocument();
    expect(screen.getByText("Disclosure Limits")).toBeInTheDocument();
    expect(screen.getByText("Voice Quality")).toBeInTheDocument();
  });

  it("keeps Level 2 demo simulator responses at strategy level", async () => {
    const user = userEvent.setup();
    renderRoute(`/questions/${secondQuestionId}/test`);

    const prompt = await screen.findByPlaceholderText("Or type a custom student message...");
    await user.type(prompt, "I used r = 5/4 because the amount changes by 4/5.{enter}");

    expect(await screen.findByText(/Strategy hint/i)).toBeInTheDocument();
    expect(screen.queryByText(/Take one next step/i)).not.toBeInTheDocument();
    expect(screen.getAllByText("Blocked").length).toBeGreaterThan(1);
  });

  it("keeps Level 1 demo simulator responses conceptual", async () => {
    const user = userEvent.setup();
    renderRoute(`/assignments/${assignmentId}`);

    await screen.findByRole("heading", { name: "Assignment Detail" });
    await user.click(screen.getByRole("radio", { name: /1 Concept Reminder/i }));
    await user.click(screen.getByRole("button", { name: /Save Assignment Policy/i }));
    expect(await screen.findByText("Saved locally in demo mode.")).toBeInTheDocument();

    cleanup();
    renderRoute(`/questions/${questionId}/test`);

    const prompt = await screen.findByPlaceholderText("Or type a custom student message...");
    await user.type(prompt, "The amounts passed along are 1, 4/5, 16/25.{enter}");

    expect(await screen.findByText(/A concept reminder/i)).toBeInTheDocument();
    expect(screen.queryByText(/geometric series/i)).not.toBeInTheDocument();
  });

  it("renders model settings", async () => {
    renderRoute("/settings/models");

    expect(await screen.findByText("Model Settings & Cost Controls")).toBeInTheDocument();
    expect(screen.getByDisplayValue("mock-tutor")).toBeInTheDocument();
  });

  it("saves model settings locally in demo mode", async () => {
    const user = userEvent.setup();
    renderRoute("/settings/models");

    const tutorModel = await screen.findByDisplayValue("mock-tutor");
    await user.clear(tutorModel);
    await user.type(tutorModel, "mock-tutor-v2");
    await user.click(screen.getByRole("button", { name: /Save Configuration/i }));

    expect(await screen.findByText("Saved locally in demo mode.")).toBeInTheDocument();
    expect(screen.getByDisplayValue("mock-tutor-v2")).toBeInTheDocument();
  });

  it("updates and saves assignment default help level in demo mode", async () => {
    const user = userEvent.setup();
    renderRoute(`/assignments/${assignmentId}`);

    await screen.findByRole("heading", { name: "Assignment Detail" });
    await user.click(screen.getByRole("radio", { name: /3 Guided Step-by-Step/i }));
    await user.click(screen.getByRole("button", { name: /Save Assignment Policy/i }));

    expect(await screen.findByText("Saved locally in demo mode.")).toBeInTheDocument();
    await waitFor(() => expect(screen.getAllByText("Level 3").length).toBeGreaterThan(0));
  });

  it("renders materials route", async () => {
    renderRoute("/materials");

    expect(await screen.findByText("Materials & Exposure Policy")).toBeInTheDocument();
    expect((await screen.findAllByText("Week 3 Lecture Notes")).length).toBeGreaterThan(0);
  });

  it("renders interactions route", async () => {
    renderRoute("/interactions");

    expect(await screen.findByText("Tutor Interactions")).toBeInTheDocument();
    expect(await screen.findByText("Evaluate a limit")).toBeInTheDocument();
  });

  it("renders analytics route", async () => {
    renderRoute("/analytics");

    expect(await screen.findByText("Analytics & Insights")).toBeInTheDocument();
    expect(await screen.findByText("Most Difficult Questions")).toBeInTheDocument();
  });

  it("does not expose RAG or embedding settings in model settings", async () => {
    renderRoute("/settings/models");

    await screen.findByText("Model Settings & Cost Controls");
    expect(screen.queryByText(/RAG/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/embedding/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/pgvector/i)).not.toBeInTheDocument();
  });
});
