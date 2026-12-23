import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Download, FileText } from "lucide-react";
import { formatCount, formatDecimal, formatInr, formatInrCompact, formatPct, cn } from "../services/format";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";

interface CfoMemoPayload {
  document_title: string;
  version: string;
  date: string;
  designation: string;
  recommendation: string;
  decision_verdict_short: string;
  observation_window: string;
  baseline: {
    cleaned_delivered_16wk: number;
    night_orders: number;
    night_order_share_pct: number;
    night_cm_after_fixed_a_inr: number;
    night_cm_after_fixed_b_inr: number;
    night_cm_after_fixed_c_inr: number;
    night_cm_per_order_a_inr: number;
    night_positive_var_cm_pct: number;
    actual_density_per_sn: number;
    break_even_continuous: number;
    break_even_rounded: number;
  };
  experiment: {
    total_assigned: number;
    orders_lift_pct: number;
    orders_p_display: string;
    conv_diff_pp: number;
    conv_holm_p: string;
    var_cm_diff_inr: number;
    var_cm_p_display: string;
    non_inferiority_margin_status?: string;
    sample_size_table?: {
      outcome: string;
      observed_sd_full: number;
      mde: string;
      alpha: number;
      multiplicity_adjustment: string;
      power_per_comparison: number;
      n_per_arm: number;
      total_3_arms: number;
      pct_of_42k_base: number;
      feasibility_vs_42k: string;
    }[];
  };
  city_action_plan: {
    city: string;
    night_orders: number;
    night_aov_inr: number;
    cm_after_fixed_a_inr: number;
    cm_per_order_a_inr: number;
    actual_density_per_sn: number;
    be_density_continuous: number | string;
    positive_stores: number;
    total_stores: number;
    recommended_strategy: string;
    conditions_and_risks: string;
  }[];
  core_questions_answered: { q: string; a: string }[];
}

export function CfoMemoPage() {
  const q = useQuery({
    queryKey: ["cfo-memo"],
    queryFn: async () => {
      const res = await fetch("/api/v1/cfo-memo");
      if (!res.ok) throw new Error(`API ${res.status}: Unable to load CFO memorandum`);
      return res.json() as Promise<CfoMemoPayload>;
    },
    staleTime: 30 * 60 * 1000,
  });

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data) return null;

  const { baseline: b, experiment: e, city_action_plan: cities, core_questions_answered: qas } = q.data;

  return (
    <div className="space-y-6">
      {/* Executive Recommendation Masthead */}
      <section className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80] p-6 sm:p-7">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-5">
          <div className="space-y-2 max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="champagne">CFO Memorandum · v{q.data.version}</Badge>
              <span className="text-[11px] font-mono text-[#B6C4D4]">{q.data.date}</span>
            </div>
            <h2 className="text-[24px] sm:text-[28px] font-semibold tracking-tight leading-snug">
              {q.data.recommendation}
            </h2>
            <p className="text-[12.5px] text-[#CBD5E1] leading-relaxed">
              {q.data.designation} · Scope: {q.data.observation_window}
            </p>
          </div>
          <div className="flex flex-wrap gap-2 shrink-0">
            <a
              href="/api/v1/cfo-memo/export.pdf"
              download="NightOwl_CFO_Memorandum.pdf"
              className="inline-flex items-center gap-1.5 bg-[#C7AD80] px-3.5 py-2 text-[12px] font-semibold text-[#101C2B] hover:bg-[#DFD0B4] transition-colors"
            >
              <Download className="h-3.5 w-3.5" /> Download A4 PDF
            </a>
            <a
              href="/api/v1/cfo-memo/export.md"
              download="NightOwl_CFO_Memorandum.md"
              className="inline-flex items-center gap-1.5 border border-white/25 px-3.5 py-2 text-[12px] font-medium text-[#F4F3EF] hover:border-[#C7AD80] transition-colors"
            >
              <FileText className="h-3.5 w-3.5" /> Markdown
            </a>
          </div>
        </div>

        <div className="mt-6 pt-5 border-t border-white/12 grid grid-cols-2 lg:grid-cols-4 gap-5">
          <div>
            <div className="eyebrow text-[#C7AD80]">Night CM (After Fixed, A)</div>
            <div className="mt-1.5 text-[23px] font-semibold tabular-nums text-[#EE9B9B]">
              {formatInrCompact(b.night_cm_after_fixed_a_inr, true)}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">{formatInr(b.night_cm_per_order_a_inr, 2, true)} / order · B: {formatInrCompact(b.night_cm_after_fixed_b_inr, true)}</div>
          </div>
          <div>
            <div className="eyebrow text-[#C7AD80]">Density vs. Break-Even</div>
            <div className="mt-1.5 text-[23px] font-semibold tabular-nums text-white">
              {formatDecimal(b.actual_density_per_sn)} / nt
            </div>
            <div className="text-[11px] text-[#B6C4D4]">BE: {formatDecimal(b.break_even_continuous)} cont. · {b.break_even_rounded} target</div>
          </div>
          <div>
            <div className="eyebrow text-[#C7AD80]">Free-Delivery Δ ({formatCount(e.total_assigned)})</div>
            <div className="mt-1.5 text-[23px] font-semibold tabular-nums text-[#EE9B9B]">
              {formatInr(e.var_cm_diff_inr, 2, true)} / user
            </div>
            <div className="text-[11px] text-[#B6C4D4]">Orders {formatPct(e.orders_lift_pct, 2, true)} · Conv p={e.conv_holm_p}</div>
          </div>
          <div>
            <div className="eyebrow text-[#C7AD80]">Pre-Store Positive Orders</div>
            <div className="mt-1.5 text-[23px] font-semibold tabular-nums text-[#DFD0B4]">
              {formatPct(b.night_positive_var_cm_pct)}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">{formatCount(b.night_orders)} night orders ({formatPct(b.night_order_share_pct)})</div>
          </div>
        </div>
      </section>

      {/* Regional Action Plan */}
      <Sheet className="overflow-x-auto">
        <SectionHeader
          eyebrow="Capital Allocation"
          title="Regional Action Plan (4 Markets · 16 Night-Enabled Stores)"
          subtitle="Distinguishes largest total deficit (Gurugram) from worst per-order contribution (Hyderabad)"
          action={
            <Link to="/markets" className="text-[11.5px] font-semibold text-[#101C2B] hover:text-[#825D1F] inline-flex items-center gap-1">
              Open Viability Matrix <ArrowRight className="h-3 w-3" />
            </Link>
          }
        />
        <table className="w-full text-[12px] min-w-[780px]">
          <thead>
            <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
              <th className="py-2 pr-3 font-semibold">Market</th>
              <th className="py-2 px-2 text-right font-semibold">Orders</th>
              <th className="py-2 px-2 text-right font-semibold">AOV</th>
              <th className="py-2 px-2 text-right font-semibold">Post-Fixed CM (A)</th>
              <th className="py-2 px-2 text-right font-semibold">CM / Order</th>
              <th className="py-2 px-2 text-right font-semibold">Density / BE</th>
              <th className="py-2 px-2 text-center font-semibold">Pos. Stores</th>
              <th className="py-2 pl-2 font-semibold">Recommended Strategy</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#ECEAE2]">
            {cities.map((c) => (
              <tr key={c.city}>
                <td className="py-2.5 pr-3 font-semibold text-[#101C2B]">{c.city}</td>
                <td className="py-2.5 px-2 text-right tabular-nums">{formatCount(c.night_orders)}</td>
                <td className="py-2.5 px-2 text-right tabular-nums">{formatInr(c.night_aov_inr, 2)}</td>
                <td className={cn("py-2.5 px-2 text-right tabular-nums font-semibold", c.cm_after_fixed_a_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                  {formatInr(c.cm_after_fixed_a_inr, 0, true)}
                </td>
                <td className={cn("py-2.5 px-2 text-right tabular-nums font-semibold", c.cm_per_order_a_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                  {formatInr(c.cm_per_order_a_inr, 2, true)}
                </td>
                <td className="py-2.5 px-2 text-right tabular-nums">{formatDecimal(c.actual_density_per_sn)} / {c.be_density_continuous}</td>
                <td className="py-2.5 px-2 text-center tabular-nums">{c.positive_stores}/{c.total_stores}</td>
                <td className="py-2.5 pl-2 font-medium text-[#26384A]">{c.recommended_strategy}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Sheet>

      {/* 7 Core Executive Questions */}
      <Sheet>
        <SectionHeader
          eyebrow="Decision Brief"
          title="Seven Core Questions Answered"
          subtitle="Direct executive synthesis backed by validated analytical tables"
        />
        <div className="divide-y divide-[#ECEAE2]">
          {qas.map((item, i) => (
            <div key={item.q} className="py-3 grid grid-cols-1 md:grid-cols-12 gap-2">
              <div className="md:col-span-4 text-[12.5px] font-semibold text-[#101C2B]">
                <span className="font-mono text-[#946C29] mr-2">0{i + 1}</span>
                {item.q}
              </div>
              <div className="md:col-span-8 text-[12.5px] text-[#26384A] leading-relaxed">{item.a}</div>
            </div>
          ))}
        </div>
      </Sheet>

      {/* Verified Follow-Up RCT Sizing Table */}
      {e.sample_size_table && e.sample_size_table.length > 0 && (
        <Sheet className="overflow-x-auto">
          <SectionHeader
            eyebrow="Follow-Up Experiment Sizing (Not Executed)"
            title="Verified 3-Arm Sample-Size Calculations (80% Power per Comparison)"
            subtitle="Control vs. T1 (conditional free) vs. T2 (reduced fee) — no ₹0 unconditional free-delivery arm. Equal allocation normal approximation."
          />
          <table className="w-full text-[11.5px] min-w-[780px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-2 font-semibold">Outcome</th>
                <th className="py-2 px-2 text-right font-semibold">Observed SD</th>
                <th className="py-2 px-2 font-semibold">MDE</th>
                <th className="py-2 px-2 font-semibold">α (Multiplicity)</th>
                <th className="py-2 px-2 text-right font-semibold">Req. / Arm</th>
                <th className="py-2 px-2 text-right font-semibold">3-Arm Total</th>
                <th className="py-2 pl-2 text-right font-semibold">vs. 42k Base</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {e.sample_size_table.map((s) => (
                <tr key={`${s.outcome}-${s.mde}-${s.alpha}`}>
                  <td className="py-2 pr-2 font-medium text-[#101C2B]">{s.outcome}</td>
                  <td className="py-2 px-2 text-right tabular-nums">{s.observed_sd_full.toFixed(4)}</td>
                  <td className="py-2 px-2">{s.mde}</td>
                  <td className="py-2 px-2 text-[#5C6B7C]">{s.alpha.toFixed(3)} ({s.multiplicity_adjustment})</td>
                  <td className="py-2 px-2 text-right tabular-nums font-semibold">{formatCount(s.n_per_arm)}</td>
                  <td className="py-2 px-2 text-right tabular-nums font-semibold">{formatCount(s.total_3_arms)}</td>
                  <td className="py-2 pl-2 text-right">
                    <Badge tone={s.feasibility_vs_42k === "EXCEEDS_42K_BASE" ? "negative" : s.feasibility_vs_42k === "TIGHT_CAPACITY" ? "warning" : "positive"}>
                      {s.pct_of_42k_base.toFixed(1)}% · {s.feasibility_vs_42k.replaceAll("_", " ")}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {e.non_inferiority_margin_status && (
            <p className="mt-2.5 text-[11.5px] text-[#73521A] border-l-2 border-[#946C29] bg-[#F8F2E6]/70 px-3 py-2">
              <strong>Non-inferiority note:</strong> {e.non_inferiority_margin_status}
            </p>
          )}
        </Sheet>
      )}

      {/* Evidence Cross-Links */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-[12px]">
        {[
          { to: "/financials", label: "Financial Statement" },
          { to: "/experiment", label: "Experiment Dossier" },
          { to: "/simulator", label: "Scenario Modelling" },
          { to: "/business-answers", label: "Official 12 Q&A" },
        ].map((lnk) => (
          <Link
            key={lnk.to}
            to={lnk.to}
            className="border border-[#DDD9CE] bg-white px-4 py-3 font-semibold text-[#101C2B] hover:border-[#101C2B] hover:bg-[#FAF9F6] flex items-center justify-between transition-colors"
          >
            {lnk.label}
            <ArrowRight className="h-3.5 w-3.5 text-[#825D1F]" />
          </Link>
        ))}
      </div>
    </div>
  );
}
