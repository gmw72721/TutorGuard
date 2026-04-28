import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { Materials } from "./Materials";
import { ThemeProvider } from "../contexts/ThemeContext";

function renderMaterials() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 0 },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider defaultTheme="light">
        <MemoryRouter>
          <Materials />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

describe("Materials Page", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    cleanup();
  });

  it("renders the materials page with demo data", async () => {
    renderMaterials();

    expect(await screen.findByText("Materials & Exposure Policy")).toBeInTheDocument();
    expect((await screen.findAllByText("Week 3 Lecture Notes")).length).toBeGreaterThan(0);
    expect(screen.getAllByText("Algebra Solution Key").length).toBeGreaterThan(0);
  });

  it("displays Document Retrieval status", async () => {
    renderMaterials();

    // Verify the document retrieval panel is shown for the selected material
    expect(await screen.findByText("Document Retrieval")).toBeInTheDocument();
    expect(screen.getByText("OpenAI File Search")).toBeInTheDocument();
  });
});
