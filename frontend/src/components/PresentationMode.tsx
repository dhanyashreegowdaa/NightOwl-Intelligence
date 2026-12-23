import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useApp } from "../context/AppContext";
import { api } from "../services/api";
import { formatCount, formatDecimal, formatInr, formatInrCompact, formatPct, cn } from "../services/format";
import { BrandMark } from "./BrandMark";
import { Badge } from "./ui";
import type { SimulatorInputsPayload } from "../types/api";

const SLIDE_TITLES = [
  "Executive Assessment",
  "Financial Viability",
  "Regional Contribution Deficits",
  "Experimental Evidence & Policy Verdict",
  "Interactive Strategic Scenario Modelling",
  "Analytical Integrity & Governance",
];

export function PresentationMode() {
  const { presentationOpen, setPresentationOpen, filters } = useApp();
  const [slide, setSlide] = useState(0);
  const [simInputs, setSimInputs] = useState<SimulatorInputsPayload | null>(null);

  const ovQ = useQuery({ queryKey: ["overview", filters.startDate, filters.endDate, "", "A"], queryFn: () => api.overview({ ...filters, cities: [], stores: [], scenario: "A" }), enabled: presentationOpen });
  const mktQ = useQuery({ queryKey: ["markets", filters.startDate, filters.endDate, "", "", "A"], queryFn: () => api.markets({ ...filters, cities: [], stores: [], scenario: "A" }), enabled: presentationOpen });
  const expQ = useQuery({ queryKey: ["experiment"], queryFn: api.experiment, enabled: presentationOpen });
  const baseQ = useQuery({ queryKey: ["simulator-baseline"], queryFn: api.simulatorBaseline, enabled: presentationOpen });
  const dqQ = useQuery({ queryKey: ["data-quality"], queryFn: api.dataQuality, enabled: presentationOpen });

  useEffect(() => {
    if (baseQ.data && !simInputs) setSimInputs(baseQ.data.baseline_inputs);
  }, [baseQ.data, simInputs]);

  const simRunQ = useQuery({
    queryKey: ["presentation-sim-run", simInputs],
    queryFn: () => api.simulatorRun(simInputs!),
    enabled: presentationOpen && slide === 4 && !!simInputs,
    placeholderData: (p) => p,
  });

  useEffect(() => {
    if (!presentationOpen) {
      setSlide(0);
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") setSlide((s) => Math.min(SLIDE_TITLES.length - 1, s + 1));
      else if (e.key === "ArrowLeft") setSlide((s) => Math.max(0, s - 1));
      else if (e.key === "Escape") setPresentationOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [presentationOpen, setPresentationOpen]);

  const k = ovQ.data?.kpis;
  const cities = [...(mktQ.data?.cities ?? [])].sort((a, b) => a.cm_after - b.cm_after);
  const ht = new Map((expQ.data?.hypothesis_tests ?? []).map((r) => [r.metric, r]));
  const demRow = ht.get("post_night_orders");
  const econRow = ht.get("post_night_cm_before_store_a");
  const convRow = ht.get("night_converted");
  const simRes = simRunQ.data?.result ?? baseQ.data?.baseline_result;
  const cs = dqQ.data?.cleaning_summary;

  return (
    <AnimatePresence>
      {presentationOpen && (
        <motion.div
          role="dialog"
          aria-modal="true"
          aria-label="Executive Presentation Mode"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-[60] flex flex-col bg-[#101C2B] text-[#F4F3EF]"
        >
          {/* Top presentation chrome */}
          <div className="flex items-center justify-between px-6 sm:px-10 h-14 border-b border-white/10 shrink-0">
            <div className="flex items-center gap-3">
              <BrandMark className="h-6 w-6" inverted />
              <span className="text-[11px] font-semibold tracking-[0.14em] uppercase text-[#DFD0B4]">
                Executive Briefing · Live Validated Data
              </span>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-[11.5px] font-mono text-[#B6C4D4] tabular-nums">
                {String(slide + 1).padStart(2, "0")} / {String(SLIDE_TITLES.length).padStart(2, "0")}
              </span>
              <button
                type="button"
                onClick={() => setPresentationOpen(false)}
                aria-label="Exit presentation mode"
                className="inline-flex items-center gap-1.5 border border-white/20 px-2.5 py-1 text-[11.5px] text-[#F4F3EF] hover:border-[#C7AD80] hover:text-[#DFD0B4] transition-colors"
              >
                <X className="h-3.5 w-3.5" /> Exit
              </button>
            </div>
          </div>

          {/* Slide Canvas */}
          <div className="flex-1 overflow-y-auto px-6 sm:px-12 py-10 flex items-center justify-center">
            <div className="w-full max-w-[1060px] space-y-8">
              <div>
                <div className="eyebrow text-[#C7AD80] mb-2">Section 0{slide + 1} · {SLIDE_TITLES[slide]}</div>
                <div className="h-[1px] w-16 bg-[#C7AD80]/60" />
              </div>

              {slide === 0 && k && (
                <div className="space-y-8">
                  <h2 className="text-[34px] sm:text-[44px] font-semibold tracking-tight leading-[1.12] text-white max-w-3xl">
                    {k.night_cm_after_store >= 0
                      ? "Night demand is established and contribution positive."
                      : "Demand established. Financial viability remains unproven."}
                  </h2>
                  <p className="text-[16px] text-[#CBD5E1] max-w-2xl leading-relaxed">
                    Across 8 post-launch weeks ({formatCount(k.night_store_nights)} store-nights), night orders generate positive contribution before fixed store costs, but operating deficit emerges once ₹2,300/store-night fixed dark-store costs are absorbed.
                  </p>
                  <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 border-t border-white/15 pt-7">
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Night Contribution</div>
                      <div className={cn("mt-2 text-[30px] font-semibold tabular-nums", k.night_cm_after_store >= 0 ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>
                        {formatInrCompact(k.night_cm_after_store, true)}
                      </div>
                      <div className="text-[12px] text-[#B6C4D4]">{formatInr(k.night_cm_per_order, 2, true)} / order</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Night Orders</div>
                      <div className="mt-2 text-[30px] font-semibold tabular-nums text-white">{formatCount(k.night_orders)}</div>
                      <div className="text-[12px] text-[#B6C4D4]">{formatPct(k.night_order_share_pct)} post-launch share</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Operating Density</div>
                      <div className="mt-2 text-[30px] font-semibold tabular-nums text-white">{formatDecimal(k.orders_per_store_night)}</div>
                      <div className="text-[12px] text-[#B6C4D4]">BE: {formatDecimal(k.break_even_orders_continuous)} cont. / {k.break_even_orders_rounded} target</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Net GMV (Post-Launch)</div>
                      <div className="mt-2 text-[30px] font-semibold tabular-nums text-white">{formatInrCompact(k.post_launch_net_gmv)}</div>
                      <div className="text-[12px] text-[#B6C4D4]">Merchandise value, not revenue</div>
                    </div>
                  </div>
                </div>
              )}

              {slide === 1 && k && (
                <div className="space-y-7">
                  <h2 className="text-[30px] sm:text-[36px] font-semibold tracking-tight text-white">
                    Fixed-cost absorption drives the night contribution deficit.
                  </h2>
                  <div className="divide-y divide-white/12 border-y border-white/15 text-[15px]">
                    <div className="flex justify-between py-4">
                      <span className="text-[#CBD5E1]">Contribution before fixed dark-store costs</span>
                      <span className="font-semibold tabular-nums text-[#7ED0B0]">{formatInr(k.night_cm_before_store, 2, true)} ({formatInr(k.night_cm_before_per_order, 2, true)}/ord)</span>
                    </div>
                    <div className="flex justify-between py-4">
                      <span className="text-[#CBD5E1]">Fixed night dark-store cost ({formatCount(k.night_store_nights)} store-nights × ₹2,300)</span>
                      <span className="font-semibold tabular-nums text-[#EE9B9B]">{formatInr(-k.night_fixed_store_costs, 2, true)}</span>
                    </div>
                    <div className="flex justify-between py-4 text-[18px] font-semibold">
                      <span className="text-white">Contribution after fixed store costs (Scenario A)</span>
                      <span className={cn("tabular-nums", k.night_cm_after_store >= 0 ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>{formatInr(k.night_cm_after_store, 2, true)}</span>
                    </div>
                    <div className="flex justify-between py-4 text-[14px]">
                      <span className="text-[#B6C4D4]">Night orders covering variable costs individually</span>
                      <span className="tabular-nums text-[#DFD0B4]">{formatPct(k.night_positive_var_cm_pct)}</span>
                    </div>
                  </div>
                  <p className="text-[13px] text-[#9EB0C4]">
                    Note: Contribution margin excludes corporate overhead, tech, marketing, and taxes — it is not company-wide net profit.
                  </p>
                </div>
              )}

              {slide === 2 && (
                <div className="space-y-7">
                  <h2 className="text-[30px] sm:text-[36px] font-semibold tracking-tight text-white">
                    Deficits are concentrated in lower-density markets.
                  </h2>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                    {cities.map((c) => (
                      <div key={c.city} className="border-t-2 border-[#C7AD80]/70 bg-white/[0.04] p-5 space-y-2">
                        <div className="text-[15px] font-semibold text-white">{c.city}</div>
                        <div className={cn("text-[24px] font-semibold tabular-nums", c.cm_after >= 0 ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>
                          {formatInrCompact(c.cm_after, true)}
                        </div>
                        <div className="text-[12px] text-[#B6C4D4] tabular-nums">
                          {formatInr(c.cm_per_order, 2, true)} / order
                        </div>
                        <div className="text-[12px] text-[#9EB0C4] tabular-nums">
                          {formatDecimal(c.orders_per_store_night)} orders / store-night
                        </div>
                      </div>
                    ))}
                  </div>
                  <p className="text-[13px] text-[#CBD5E1]">
                    Distinction matters: <strong>Hyderabad</strong> posts the worst per-order contribution while <strong>Gurugram</strong> carries the largest total rupee contribution deficit.
                  </p>
                </div>
              )}

              {slide === 3 && expQ.data && (
                <div className="space-y-7">
                  <h2 className="text-[30px] sm:text-[36px] font-semibold tracking-tight text-white">
                    Unconditional free delivery grows demand but destroys variable contribution.
                  </h2>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 border-y border-white/15 py-6">
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Night Orders / User (ITT)</div>
                      <div className="mt-2 text-[32px] font-semibold tabular-nums text-[#7ED0B0]">{demRow ? formatPct(demRow.rel_lift_pct, 2, true) : "—"}</div>
                      <div className="text-[12px] text-[#B6C4D4]">p = {demRow?.raw_p_display} · N = {formatCount(expQ.data.population.total_assigned)}</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Night Conversion Δ</div>
                      <div className="mt-2 text-[32px] font-semibold tabular-nums text-white">{convRow ? `${formatDecimal(convRow.abs_diff * 100, 2, true)} pp` : "—"}</div>
                      <div className="text-[12px] text-[#B6C4D4]">Holm p = {convRow?.adj_p_display} (not significant)</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Variable CM Δ / User</div>
                      <div className="mt-2 text-[32px] font-semibold tabular-nums text-[#EE9B9B]">{econRow ? formatInr(econRow.abs_diff, 2, true) : "—"}</div>
                      <div className="text-[12px] text-[#B6C4D4]">p = {econRow?.raw_p_display} · Pre-store basis</div>
                    </div>
                  </div>
                  <p className="text-[13px] text-[#9EB0C4]">
                    Causal interpretation depends on customer assignment validity; the exact randomization mechanism is undocumented.
                  </p>
                </div>
              )}

              {slide === 4 && simInputs && simRes && (
                <div className="space-y-6">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <h2 className="text-[28px] sm:text-[34px] font-semibold tracking-tight text-white">
                      Live Scenario Modelling (Python Engine)
                    </h2>
                    <Badge tone="champagne">Static What-If · Non-Causal</Badge>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                    <div className="space-y-4">
                      <div>
                        <div className="flex justify-between text-[13px] mb-1.5">
                          <span className="text-[#CBD5E1]">Orders / Store-Night</span>
                          <span className="font-mono text-[#DFD0B4] tabular-nums">{simInputs.orders_per_store_night}</span>
                        </div>
                        <input
                          type="range"
                          min={10}
                          max={70}
                          step={1}
                          value={simInputs.orders_per_store_night}
                          onChange={(e) => setSimInputs({ ...simInputs, orders_per_store_night: Number(e.target.value) })}
                          className="w-full accent-[#C7AD80]"
                        />
                      </div>
                      <div>
                        <div className="flex justify-between text-[13px] mb-1.5">
                          <span className="text-[#CBD5E1]">Average Basket GMV (₹)</span>
                          <span className="font-mono text-[#DFD0B4] tabular-nums">₹{simInputs.avg_basket_gmv}</span>
                        </div>
                        <input
                          type="range"
                          min={350}
                          max={800}
                          step={10}
                          value={simInputs.avg_basket_gmv}
                          onChange={(e) => setSimInputs({ ...simInputs, avg_basket_gmv: Number(e.target.value) })}
                          className="w-full accent-[#C7AD80]"
                        />
                      </div>
                      <div>
                        <div className="flex justify-between text-[13px] mb-1.5">
                          <span className="text-[#CBD5E1]">Average Delivery Fee (₹)</span>
                          <span className="font-mono text-[#DFD0B4] tabular-nums">₹{simInputs.avg_delivery_fee}</span>
                        </div>
                        <input
                          type="range"
                          min={0}
                          max={35}
                          step={1}
                          value={simInputs.avg_delivery_fee}
                          onChange={(e) => setSimInputs({ ...simInputs, avg_delivery_fee: Number(e.target.value) })}
                          className="w-full accent-[#C7AD80]"
                        />
                      </div>
                      <button
                        type="button"
                        onClick={() => baseQ.data && setSimInputs(baseQ.data.baseline_inputs)}
                        className="text-[12px] text-[#C7AD80] underline underline-offset-4 hover:text-white"
                      >
                        Restore observed baseline
                      </button>
                    </div>
                    <div className="border-l border-white/15 pl-0 md:pl-8 space-y-4">
                      <div>
                        <div className="eyebrow text-[#C7AD80]">Projected Total Contribution</div>
                        <div className={cn("mt-1 text-[38px] font-semibold tabular-nums", simRes.is_profitable ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>
                          {formatInr(simRes.cm_after_store, 0, true)}
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-4 text-[13px]">
                        <div>
                          <div className="text-[#9EB0C4]">CM / Order</div>
                          <div className="font-semibold tabular-nums text-white">{formatInr(simRes.cm_after_per_order, 2, true)}</div>
                        </div>
                        <div>
                          <div className="text-[#9EB0C4]">Break-Even Density</div>
                          <div className="font-semibold tabular-nums text-white">
                            {simRes.break_even_orders_continuous !== null ? `${formatDecimal(simRes.break_even_orders_continuous)} cont.` : "Unattainable"}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {slide === 5 && cs && (
                <div className="space-y-7">
                  <h2 className="text-[30px] sm:text-[36px] font-semibold tracking-tight text-white">
                    Auditable, reproducible evidence — zero black-box numbers.
                  </h2>
                  <div className="grid grid-cols-2 lg:grid-cols-4 gap-5 border-y border-white/15 py-6">
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Raw Rows</div>
                      <div className="mt-2 text-[26px] font-semibold tabular-nums text-white">{formatCount(cs.deduplication.raw_rows)}</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Cleaned Delivered</div>
                      <div className="mt-2 text-[26px] font-semibold tabular-nums text-white">{formatCount(cs.delivered_orders.final_valid_delivered_orders)}</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Duplicates Removed</div>
                      <div className="mt-2 text-[26px] font-semibold tabular-nums text-white">{formatCount(cs.deduplication.exact_duplicates_removed + cs.deduplication.semantic_duplicates_removed)}</div>
                    </div>
                    <div>
                      <div className="eyebrow text-[#C7AD80]">Raw UTC Rows</div>
                      <div className="mt-2 text-[26px] font-semibold tabular-nums text-white">{formatCount(cs.deduplication.raw_utc_timestamp_rows)}</div>
                    </div>
                  </div>
                  <p className="text-[13.5px] text-[#CBD5E1]">
                    9/9 raw files preserve original SHA-256 checksums. 12/12 official competition business questions are backed by standalone DuckDB SQL queries and automated cross-validation.
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Bottom slide navigation */}
          <div className="flex items-center justify-between px-6 sm:px-10 h-14 border-t border-white/10 shrink-0">
            <button
              type="button"
              onClick={() => setSlide((s) => Math.max(0, s - 1))}
              disabled={slide === 0}
              className="inline-flex items-center gap-1.5 text-[12.5px] text-[#DFD0B4] disabled:opacity-35 hover:text-white transition-colors"
            >
              <ChevronLeft className="h-4 w-4" /> Previous
            </button>
            <div className="flex items-center gap-2">
              {SLIDE_TITLES.map((t, i) => (
                <button
                  key={t}
                  type="button"
                  aria-label={`Go to slide ${i + 1}: ${t}`}
                  onClick={() => setSlide(i)}
                  className={cn(
                    "h-1.5 transition-all",
                    i === slide ? "w-8 bg-[#C7AD80]" : "w-3 bg-white/25 hover:bg-white/50"
                  )}
                />
              ))}
            </div>
            <button
              type="button"
              onClick={() => setSlide((s) => Math.min(SLIDE_TITLES.length - 1, s + 1))}
              disabled={slide === SLIDE_TITLES.length - 1}
              className="inline-flex items-center gap-1.5 text-[12.5px] text-[#DFD0B4] disabled:opacity-35 hover:text-white transition-colors"
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
