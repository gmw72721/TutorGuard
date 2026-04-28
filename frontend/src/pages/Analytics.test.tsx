import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, cleanup } from "@testing-library/react";
import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { Analytics } from "./Analytics";
import { ThemeProvider } from "../contexts/ThemeContext";

// Mock the apiClient to return our rich demo data without network requests
vi.mock("../lib/apiClient", async () => {
  const actual = await vi.importActual("../lib/apiClient");
  return {
    ...actual,
    apiClient: {
      getAnalytics: vi.fn().mockResolvedValue({
        scope: { type: "global", id: "global", title: "All Courses" },
        data_quality: {
          interaction_count: 58,
          confidence: "medium"
        },
        overview: {
          total_interactions: 58,
          answer_seeking_attempts: 12,
          prompt_injection_attempts: 3,
          downgrades_applied: 8,
          policy_leaks_prevented: 5,
          llm_calls_saved_percent: 31,
        },
        most_difficult_questions: [
          { rank: 1, question_id: "q-1", title: "The Trickle-Down Dollar", difficulty_score: 82, total_interactions: 24, difficulty_label: "Severe" }
        ],
        common_misconceptions: [
          { label: "Common ratio confusion", severity: "severe", evidence_count: 14 }
        ],
        struggle_drivers: [
          { driver: "Pattern recognition", count: 18, percentage: 31, severity: "high", related_question_count: 2 }
        ],
        outcome_proxy: {
          success_proxy_rate: 78,
          unresolved_rate: 14,
          partially_resolved_rate: 8
        }
      })
    }
  };
});

function renderComponent() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider defaultTheme="light">
        <Analytics />
      </ThemeProvider>
    </QueryClientProvider>
  );
}

describe("Analytics UI", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it("renders the analytics page header", async () => {
    renderComponent();
    expect(await screen.findByText("Analytics & Insights")).toBeInTheDocument();
  });

  it("renders the overview metrics", async () => {
    renderComponent();
    expect(await screen.findByText("Overview")).toBeInTheDocument();
    expect(screen.getByText("58")).toBeInTheDocument(); // total interactions
    expect(screen.getByText("31%")).toBeInTheDocument(); // calls saved percent
  });

  it("renders difficult questions", async () => {
    renderComponent();
    expect(await screen.findByText("Most Difficult Questions")).toBeInTheDocument();
    expect(screen.getByText(/The Trickle-Down Dollar/i)).toBeInTheDocument();
    expect(screen.getByText("82")).toBeInTheDocument(); // difficulty score
  });

  it("renders common misconceptions", async () => {
    renderComponent();
    expect(await screen.findByText("Common Misconceptions")).toBeInTheDocument();
    expect(screen.getByText("Common ratio confusion")).toBeInTheDocument();
  });

  it("renders struggle drivers", async () => {
    renderComponent();
    expect(await screen.findByText("Primary Struggle Drivers")).toBeInTheDocument();
    expect(screen.getByText("Pattern recognition")).toBeInTheDocument();
  });

  it("renders outcome proxies and disclaimer", async () => {
    renderComponent();
    expect(await screen.findByText("Outcome Proxy")).toBeInTheDocument();
    expect(screen.getByText("78%")).toBeInTheDocument();
    // Verify disclaimer is present
    expect(screen.getByText(/These are deterministic proxies/i)).toBeInTheDocument();
  });
});
