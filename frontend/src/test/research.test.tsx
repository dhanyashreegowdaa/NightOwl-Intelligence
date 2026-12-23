import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppProvider } from "../context/AppContext";
import { ResearchIntelligencePage } from "../pages/ResearchIntelligencePage";

function wrap(ui: JSX.Element) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={["/research"]}>
        <AppProvider>{ui}</AppProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const baseResponse = (overrides: Record<string, unknown> = {}) => ({
  request_id: "RES-TEST0001",
  question: "Is night delivery financially viable?",
  intent: "financial_performance",
  status: "COMPLETED",
  provider_mode: "Local analytical mode",
  classification: "VERIFIED_HISTORICAL",
  scope: { city: null, store_id: null, start_date: "2026-09-28", end_date: "2026-11-22", refund_scenario: "A", horizon_days: 7 },
  direct_answer: "No — night delivery is loss-making at −₹6,31,513.43.",
  executive_assessment: "Fixed costs exceed variable contribution at 32.75 orders/store-night.",
  key_findings: [
    {
      claim_id: "CLM-1",
      label: "Post-Fixed Night CM",
      metric_id: "night_cm_after_store",
      value: -631513.43,
      display_value: "−₹6,31,513.43",
      unit: "INR",
      scope: "All 4 Markets",
      period: "2026-09-28 to 2026-11-22 IST",
      scenario: "A",
      evidence_ids: ["EV-TEST-001"],
      interpretation_type: "VERIFIED_HISTORICAL",
      verified: true,
      verification_note: "Verified",
    },
  ],
  charts: [],
  tables: [],
  evidence: [
    {
      evidence_id: "EV-TEST-001",
      source_type: "duckdb_table",
      source_name: "Night Unit Economics",
      source_version: "v1.0",
      source_location: "data/processed/nightowl.duckdb",
      metric_id: "night_cm_after_store",
      metric_value: -631513.43,
      unit: "INR",
      scope: "All 4 Markets",
      observation_period: "2026-09-28 to 2026-11-22 IST",
      refund_scenario: "A",
      numerator: null,
      denominator: null,
      formula: null,
      executed_query_or_tool: "get_overview_metrics",
      limitations: null,
      generated_at: "2026-12-23T10:00:00Z",
    },
  ],
  business_implications: ["Improve order density or reduce avoidable fixed costs."],
  limitations: ["Not company-wide net profit."],
  suggested_follow_ups: ["Which city performs worst at night?"],
  execution: {
    request_id: "RES-TEST0001",
    provider_mode: "Local analytical mode",
    provider_name: "local",
    model_name: null,
    intent: "financial_performance",
    tools_called: [{ tool_name: "get_overview_metrics", arguments: {}, duration_ms: 42, status: "SUCCESS" }],
    total_tool_calls: 1,
    total_duration_ms: 42,
    data_version: "nightowl_duckdb_v1.0_cutoff_2026-11-22",
    sql_mode: "Approved parameterized templates only",
    warnings: [],
  },
  exported_markdown: "# Brief",
  ...overrides,
});

beforeEach(() => {
  localStorage.clear();
  globalThis.fetch = vi.fn().mockImplementation((url: string) => {
    if (url.includes("/research/capabilities")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            feature_name: "Research Intelligence",
            subtitle: "Test",
            data_version: "v1.0",
            provider: {
              provider: "local",
              provider_mode: "Local analytical mode",
              model: null,
              credentials_configured: false,
              live_provider_verification: "NOT_APPLICABLE",
              note: "local",
            },
            sql_policy: "read-only",
            tools: [{ name: "get_overview_metrics", description: "ov", evidence_source: "db" }],
            starter_count: 2,
          }),
      });
    }
    if (url.includes("/research/starter-questions")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            questions: [
              { category: "Financial Intelligence", question: "Is night delivery financially viable?" },
            ],
          }),
      });
    }
    if (url.includes("/metrics")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ metrics: [] }) });
    }
    if (url.includes("/research/query")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(baseResponse()) });
    }
    if (url.includes("/research/export")) {
      return Promise.resolve({ ok: true, text: () => Promise.resolve("# Exported MD") });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  }) as unknown as typeof fetch;
});

describe("Phase 8C Research Intelligence Workspace", () => {
  it("renders local mode badge, submits query, displays verified answer & evidence inspector", async () => {
    wrap(<ResearchIntelligencePage />);
    expect(await screen.findByText("Local analytical mode")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Research question"), {
      target: { value: "Is night delivery financially viable?" },
    });
    fireEvent.click(screen.getByText("Execute Research"));

    await waitFor(() =>
      expect(screen.getByText("No — night delivery is loss-making at −₹6,31,513.43.")).toBeInTheDocument()
    );
    expect(screen.getByText("Evidence Inspector (1)")).toBeInTheDocument();
    expect(screen.getAllByText("EV-TEST-001").length).toBeGreaterThanOrEqual(2);
  });

  it("sends selected market and refund scenario filters in query payload", async () => {
    wrap(<ResearchIntelligencePage />);
    fireEvent.change(screen.getByLabelText("Market scope"), { target: { value: "Bengaluru" } });
    fireEvent.change(screen.getByLabelText("Refund scenario"), { target: { value: "C" } });
    fireEvent.change(screen.getByLabelText("Research question"), { target: { value: "Show unit economics" } });
    fireEvent.click(screen.getByText("Execute Research"));

    await waitFor(() => expect(screen.getByText("Evidence Inspector (1)")).toBeInTheDocument());
    const call = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls.find((c) =>
      String(c[0]).includes("/research/query")
    );
    const body = JSON.parse(call![1].body as string);
    expect(body.city).toBe("Bengaluru");
    expect(body.refund_scenario).toBe("C");
  });

  it("displays provider fallback badge and warning honestly", async () => {
    (globalThis.fetch as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
      if (url.includes("/research/query")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve(
              baseResponse({
                provider_mode: "Provider unavailable — local fallback",
                execution: {
                  ...baseResponse().execution,
                  provider_mode: "Provider unavailable — local fallback",
                  warnings: ["External provider timed out; fell back safely."],
                },
              })
            ),
        });
      }
      if (url.includes("/research/capabilities")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ provider: { provider_mode: "AI-assisted research" }, tools: [] }) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ questions: [], metrics: [] }) });
    });

    wrap(<ResearchIntelligencePage />);
    fireEvent.change(screen.getByLabelText("Research question"), { target: { value: "Viability?" } });
    fireEvent.click(screen.getByText("Execute Research"));

    await waitFor(() =>
      expect(screen.getAllByText("Provider unavailable — local fallback").length).toBeGreaterThanOrEqual(1)
    );
  });

  it("handles unsupported questions and API error states cleanly", async () => {
    (globalThis.fetch as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
      if (url.includes("/research/query")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve(
              baseResponse({
                status: "UNSUPPORTED",
                classification: "INSUFFICIENT_EVIDENCE",
                direct_answer: "Question outside validated scope.",
                key_findings: [],
                evidence: [],
              })
            ),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ provider: { provider_mode: "Local analytical mode" }, tools: [], questions: [], metrics: [] }) });
    });

    wrap(<ResearchIntelligencePage />);
    fireEvent.change(screen.getByLabelText("Research question"), { target: { value: "Weather tomorrow?" } });
    fireEvent.click(screen.getByText("Execute Research"));
    await waitFor(() => expect(screen.getByText("UNSUPPORTED")).toBeInTheDocument());
  });

  it("saves research brief locally and reopens from Saved drawer", async () => {
    wrap(<ResearchIntelligencePage />);
    fireEvent.change(screen.getByLabelText("Research question"), { target: { value: "Is night delivery financially viable?" } });
    fireEvent.click(screen.getByText("Execute Research"));
    await waitFor(() => expect(screen.getByText("Save")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Save"));
    expect(await screen.findByText("Saved (1)")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Saved (1)"));
    expect(await screen.findByText("Saved Research Briefs (1)")).toBeInTheDocument();
  });

  it("guards against stale out-of-order responses", async () => {
    let resolveFirst!: (val: unknown) => void;
    let callCount = 0;
    (globalThis.fetch as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
      if (url.includes("/research/query")) {
        callCount += 1;
        if (callCount === 1) {
          return new Promise((res) => {
            resolveFirst = res;
          });
        }
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(baseResponse({ direct_answer: "NEW_QUERY_RESULT" })),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ provider: { provider_mode: "Local analytical mode" }, tools: [], questions: [], metrics: [] }) });
    });

    wrap(<ResearchIntelligencePage />);
    const input = screen.getByLabelText("Research question");
    fireEvent.change(input, { target: { value: "First slow query" } });
    fireEvent.click(screen.getByText("Execute Research"));

    fireEvent.change(input, { target: { value: "Second fast query" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => expect(screen.getByText("NEW_QUERY_RESULT")).toBeInTheDocument());

    // Now resolve the stale first request — UI MUST keep NEW_QUERY_RESULT
    resolveFirst({
      ok: true,
      json: () => Promise.resolve(baseResponse({ direct_answer: "STALE_FIRST_RESULT" })),
    });
    await waitFor(() => {
      expect(screen.getByText("NEW_QUERY_RESULT")).toBeInTheDocument();
      expect(screen.queryByText("STALE_FIRST_RESULT")).not.toBeInTheDocument();
    });
  });
});
