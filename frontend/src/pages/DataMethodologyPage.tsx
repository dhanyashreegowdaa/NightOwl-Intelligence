import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, FileCheck2, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { formatCount, formatInr, cn } from "../services/format";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";

type GovTab = "integrity" | "lineage" | "methodology" | "validation";

export function DataMethodologyPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = (searchParams.get("tab") as GovTab) || "integrity";
  const tab: GovTab = ["integrity", "lineage", "methodology", "validation"].includes(initialTab)
    ? initialTab
    : "integrity";
  const [selectedNode, setSelectedNode] = useState<number>(0);

  const q = useQuery({
    queryKey: ["data-quality"],
    queryFn: api.dataQuality,
    staleTime: 60 * 60 * 1000,
  });

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data) return null;

  const { cleaning_summary: cs, manifest, cleaning_audit, dq_issues, historical_validation_reports } = q.data;

  const lineageNodes = [
    {
      step: "01",
      title: "Raw Source Files",
      metric: `${formatCount(cs.deduplication.raw_rows)} rows`,
      subtitle: "9 immutable files",
      inputs: "orders.csv, customers.csv, stores.csv, riders.csv, experiment_assignment.csv, cost_rider_by_hour.csv, cost_sheet.json, README.md, questions.md",
      transform: "SHA-256 checksums captured prior to cleaning; read-only profiling via src/profile_data.py.",
      outputs: "Baseline manifest & Phase 1 data quality issue register.",
    },
    {
      step: "02",
      title: "Deduplication",
      metric: `−${formatCount(cs.deduplication.exact_duplicates_removed + cs.deduplication.semantic_duplicates_removed)} dups`,
      subtitle: "Exact & semantic",
      inputs: `${formatCount(cs.deduplication.raw_rows)} raw order rows including negative refund rows.`,
      transform: `Removes ${formatCount(cs.deduplication.exact_duplicates_removed)} exact duplicate rows and ${formatCount(cs.deduplication.semantic_duplicates_removed)} semantic duplicates while preserving legitimate refund rows linked by parent_order_id.`,
      outputs: "Deduplicated orders stream + quarantined duplicate audit table.",
    },
    {
      step: "03",
      title: "Exclusions & Refunds",
      metric: `${formatCount(cs.refund_reconciliation.unique_refund_transactions)} refunds`,
      subtitle: "Parent-cohort linked",
      inputs: "Deduplicated orders, test flags, cancelled orders, and negative refund transactions.",
      transform: `Excludes ${formatCount(cs.exclusions.test_orders_unique_rows)} test orders and ${formatCount(cs.exclusions.cancelled_orders_unique_rows)} cancelled orders from delivered metrics; prevents ${formatInr(cs.refund_reconciliation.total_dup_refund_inflation_prevented_inr, 0)} duplicate refund inflation.`,
      outputs: "orders_reconciled + refund_transactions_clean + excluded_records_audit.",
    },
    {
      step: "04",
      title: "IST & City Normalization",
      metric: `${formatCount(cs.delivered_orders.utc_converted_rows)} UTC→IST`,
      subtitle: "Single conversion",
      inputs: "Mixed UTC (legacy_pos) & IST timestamps; non-canonical city spellings.",
      transform: `Converts UTC rows once to Asia/Kolkata before night-window (00:00–03:59 IST) classification; standardizes ${formatCount(cs.delivered_orders.city_standardized_rows)} city spellings across 4 canonical markets.`,
      outputs: "orders_delivered_clean with verified IST dates, hours, and bands.",
    },
    {
      step: "05",
      title: "DuckDB Warehouse",
      metric: `${formatCount(cs.delivered_orders.final_valid_delivered_orders)} orders`,
      subtitle: `${formatCount(cs.store_night_calendar.total_store_nights)} store-nights`,
      inputs: "Cleaned tables + night_store_calendar + experiment_assignment + cost_rider_by_hour.",
      transform: "Materializes order_unit_economics, store_night_profitability, experiment_user_metrics (42k ITT), and business_questions_answers (Q1–Q12).",
      outputs: "Read-only data/processed/nightowl.duckdb serving FastAPI & Streamlit.",
    },
  ];

  const tabs: { key: GovTab; label: string }[] = [
    { key: "integrity", label: "Data Integrity" },
    { key: "lineage", label: "Interactive Data Lineage" },
    { key: "methodology", label: "Methodology & Register" },
    { key: "validation", label: "Validation & Limitations" },
  ];

  const activeNode = lineageNodes[selectedNode] ?? lineageNodes[0];

  return (
    <div className="space-y-6">
      {/* Summary Header Band */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#DDD9CE] bg-white divide-y lg:divide-y-0 lg:divide-x divide-[#E9E6DE]">
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Raw Order Rows</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">{formatCount(cs.deduplication.raw_rows)}</div>
          <div className="text-[11px] text-[#5C6B7C]">UTC stamped: {formatCount(cs.deduplication.raw_utc_timestamp_rows)}</div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Cleaned Delivered</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#216B53]">{formatCount(cs.delivered_orders.final_valid_delivered_orders)}</div>
          <div className="text-[11px] text-[#5C6B7C]">16-week observation window</div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Duplicates Removed</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">
            {formatCount(cs.deduplication.exact_duplicates_removed + cs.deduplication.semantic_duplicates_removed)}
          </div>
          <div className="text-[11px] text-[#5C6B7C]">
            {formatCount(cs.deduplication.exact_duplicates_removed)} exact · {formatCount(cs.deduplication.semantic_duplicates_removed)} semantic
          </div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Refunds Preserved</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">
            {formatCount(cs.refund_reconciliation.unique_refund_transactions)}
          </div>
          <div className="text-[11px] text-[#5C6B7C]">{formatInr(cs.refund_reconciliation.total_refund_amount_inr, 0)} linked</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap border-b border-[#DDD9CE]">
        {tabs.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setSearchParams({ tab: t.key })}
            className={cn(
              "px-4 py-2.5 text-[12.5px] font-medium border-b-2 transition-colors",
              tab === t.key ? "border-[#101C2B] text-[#101C2B]" : "border-transparent text-[#5C6B7C] hover:text-[#101C2B]"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "integrity" && (
        <div className="space-y-5">
          <Sheet className="overflow-x-auto">
            <SectionHeader
              eyebrow="Sequential Reconciliation"
              title="Raw-to-Cleaned Audit Trail"
              subtitle="Non-overlapping sequential row deltas — no customer identifiers or PII exposed"
            />
            <table className="w-full text-[12px] min-w-[740px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                  <th className="py-2 pr-2">#</th>
                  <th className="py-2 px-2">Stage</th>
                  <th className="py-2 px-2">Category</th>
                  <th className="py-2 px-2 text-right">Delta</th>
                  <th className="py-2 px-2 text-right">Running Total</th>
                  <th className="py-2 px-2">Disposition</th>
                  <th className="py-2 pl-2">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {cleaning_audit.map((a) => (
                  <tr key={`${a.step_order}-${a.stage}`}>
                    <td className="py-1.5 pr-2 tabular-nums text-[#5C6B7C]">{a.step_order}</td>
                    <td className="py-1.5 px-2 font-medium text-[#101C2B]">{a.stage}</td>
                    <td className="py-1.5 px-2 text-[#26384A]">{a.category}</td>
                    <td className="py-1.5 px-2 text-right tabular-nums">{formatCount(a.row_delta)}</td>
                    <td className="py-1.5 px-2 text-right tabular-nums font-semibold">{formatCount(a.running_total)}</td>
                    <td className="py-1.5 px-2"><Badge>{a.disposition}</Badge></td>
                    <td className="py-1.5 pl-2 text-[#5C6B7C] max-w-[280px]">{a.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Sheet>

          <Sheet className="overflow-x-auto">
            <SectionHeader
              eyebrow="Immutable Raw Sources"
              title="SHA-256 File Integrity Manifest"
              subtitle="Checksums recorded during Phase 2 cleaning verification"
            />
            <table className="w-full text-[12px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase text-[#5C6B7C]">
                  <th className="py-1.5 pr-2">File</th>
                  <th className="py-1.5 px-2">SHA-256 Prefix</th>
                  <th className="py-1.5 pl-2 text-right">Status at Cleaning</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {manifest.map((m) => (
                  <tr key={m.file}>
                    <td className="py-1.5 pr-2 font-mono text-[#101C2B]">{m.file}</td>
                    <td className="py-1.5 px-2 font-mono text-[#5C6B7C]">{m.sha256_prefix}…</td>
                    <td className="py-1.5 pl-2 text-right">
                      <span className="inline-flex items-center gap-1 text-[#216B53] font-medium">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {m.verified_at_cleaning ? "Verified" : "Pending"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Sheet>
        </div>
      )}

      {tab === "lineage" && (
        <div className="space-y-5">
          <Sheet>
            <SectionHeader
              eyebrow="Interactive Architecture"
              title="Source-to-Warehouse Data Lineage"
              subtitle="Click any stage node to inspect exact inputs, transformations, and materialized outputs"
            />
            <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-stretch">
              {lineageNodes.map((node, idx) => {
                const active = selectedNode === idx;
                return (
                  <div key={node.step} className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedNode(idx)}
                      className={cn(
                        "flex-1 text-left border p-3.5 h-full transition-colors",
                        active
                          ? "bg-[#101C2B] text-white border-[#C7AD80]"
                          : "bg-[#F4F3EF] text-[#101C2B] border-[#DDD9CE] hover:border-[#101C2B]"
                      )}
                    >
                      <div className={cn("eyebrow", active ? "text-[#C7AD80]" : "text-[#5C6B7C]")}>
                        Stage {node.step}
                      </div>
                      <div className="mt-1 text-[13px] font-semibold">{node.title}</div>
                      <div className={cn("mt-1.5 text-[14px] font-semibold tabular-nums", active ? "text-[#DFD0B4]" : "text-[#101C2B]")}>
                        {node.metric}
                      </div>
                      <div className={cn("text-[11px] mt-0.5", active ? "text-[#B6C4D4]" : "text-[#5C6B7C]")}>
                        {node.subtitle}
                      </div>
                    </button>
                    {idx < lineageNodes.length - 1 && (
                      <ArrowRight className="hidden md:block h-4 w-4 text-[#946C29] shrink-0" />
                    )}
                  </div>
                );
              })}
            </div>
          </Sheet>

          <Sheet className="border-t-2 border-t-[#C7AD80]">
            <div className="eyebrow text-[#825D1F] mb-1">Stage {activeNode.step} · Transformation Specification</div>
            <h3 className="text-[16px] font-semibold text-[#101C2B]">{activeNode.title}</h3>
            <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-5 text-[12.5px] border-t border-[#E9E6DE] pt-4">
              <div>
                <div className="eyebrow text-[#5C6B7C] mb-1">Inputs</div>
                <p className="text-[#26384A] leading-relaxed">{activeNode.inputs}</p>
              </div>
              <div>
                <div className="eyebrow text-[#5C6B7C] mb-1">Transformation</div>
                <p className="text-[#101C2B] leading-relaxed">{activeNode.transform}</p>
              </div>
              <div>
                <div className="eyebrow text-[#216B53] mb-1">Materialized Output</div>
                <p className="text-[#26384A] leading-relaxed">{activeNode.outputs}</p>
              </div>
            </div>
          </Sheet>
        </div>
      )}

      {tab === "methodology" && (
        <div className="space-y-5">
          <Sheet className="overflow-x-auto">
            <SectionHeader
              eyebrow="Phase 1 Register"
              title="Data Quality Issue Register"
              subtitle="Documented prior to cleaning decisions with overlap disclosures"
            />
            <table className="w-full text-[12px] min-w-[780px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase text-[#5C6B7C]">
                  <th className="py-2 pr-2">ID</th>
                  <th className="py-2 px-2">Table</th>
                  <th className="py-2 px-2">Severity</th>
                  <th className="py-2 px-2">Summary</th>
                  <th className="py-2 px-2 text-right">Affected Rows</th>
                  <th className="py-2 pl-2">Overlap Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {dq_issues.map((d) => (
                  <tr key={d.issue_id}>
                    <td className="py-1.5 pr-2 font-mono text-[#101C2B] font-semibold">{d.issue_id}</td>
                    <td className="py-1.5 px-2 font-mono text-[#5C6B7C]">{d.table}</td>
                    <td className="py-1.5 px-2">
                      <Badge tone={d.severity.toLowerCase() === "high" ? "negative" : d.severity.toLowerCase() === "medium" ? "warning" : "neutral"}>
                        {d.severity}
                      </Badge>
                    </td>
                    <td className="py-1.5 px-2 text-[#101C2B]">{d.issue_summary}</td>
                    <td className="py-1.5 px-2 text-right tabular-nums">{formatCount(d.affected_rows)}</td>
                    <td className="py-1.5 pl-2 text-[#5C6B7C] max-w-[260px]">{d.overlap_notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Sheet>
        </div>
      )}

      {tab === "validation" && (
        <div className="space-y-5">
          <Sheet>
            <SectionHeader
              eyebrow="Loaded Historical Snapshots"
              title="Persisted Validation Reports (Phases 2–5)"
              subtitle="Read from saved validation artifacts — not re-executed live on page load"
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {historical_validation_reports.map((r) => (
                <div key={r.report} className="flex items-center justify-between gap-3 border border-[#DDD9CE] bg-[#FAF9F6] p-3.5 text-[12.5px]">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileCheck2 className="h-4 w-4 text-[#216B53] shrink-0" />
                    <div className="min-w-0">
                      <div className="font-mono text-[12px] text-[#101C2B] truncate">{r.report}</div>
                      <div className="text-[11px] text-[#5C6B7C]">{r.summary}</div>
                    </div>
                  </div>
                  <Badge tone={r.all_passed ? "positive" : "warning"}>
                    {r.all_passed ? "Loaded: PASS" : "Check"}
                  </Badge>
                </div>
              ))}
            </div>
          </Sheet>

          <Sheet>
            <div className="flex items-center gap-2 mb-3">
              <ShieldCheck className="h-4 w-4 text-[#101C2B]" />
              <h2 className="text-[14.5px] font-semibold text-[#101C2B]">Methodological Assumptions & Limitations</h2>
            </div>
            <ul className="space-y-2.5 text-[12.5px] text-[#26384A] list-disc pl-5 leading-relaxed">
              <li><strong>Official Revenue Formula:</strong> Net revenue = 0.22 × (Gross GMV − discount) + delivery fee per <code className="font-mono">cost_sheet.json</code>. GMV is merchandise transacted, not company revenue.</li>
              <li><strong>Refund Sensitivity:</strong> Scenario A (official) makes no refund deduction; Scenario B (−22%) is a simplified sensitivity assumption; Scenario C (−100%) is a full-loss stress test.</li>
              <li><strong>Contribution Boundary:</strong> Excludes corporate overhead, marketing, technology, and taxes. Do not interpret contribution margin as company-wide net profit.</li>
              <li><strong>Experiment Assignment:</strong> Exact randomization mechanism and intended allocation ratio are undocumented; causal ITT interpretation depends on assignment validity.</li>
              <li><strong>SLA & Repeat Scope:</strong> Night SLA is 15 min vs. 10 min day SLA. Repeat ordering reflects an 8-week observation window, not long-term retention.</li>
              <li><strong>Scenario Engine:</strong> Deterministic static calculations assuming zero demand elasticity to delivery fee changes unless modeled explicitly.</li>
            </ul>
          </Sheet>
        </div>
      )}
    </div>
  );
}
