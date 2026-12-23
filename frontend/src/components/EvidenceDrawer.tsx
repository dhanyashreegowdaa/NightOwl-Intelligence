import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, BookOpen, CheckCircle2, Database, Filter, Sigma, X } from "lucide-react";
import { useApp } from "../context/AppContext";
import { Badge } from "./ui";

const SCENARIO_LABEL: Record<string, string> = {
  A: "Scenario A — Official Cost Sheet (0% refund deduction)",
  B: "Scenario B — Margin Reversal Sensitivity (22% deduction)",
  C: "Scenario C — Full Refund Stress Test (100% deduction)",
};

export function EvidenceDrawer() {
  const { evidenceMetricId, evidenceMetric, closeEvidence, filters } = useApp();

  return (
    <AnimatePresence>
      {evidenceMetricId && (
        <>
          <motion.div
            key="backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16 }}
            className="fixed inset-0 z-50 bg-[#101C2B]/40 backdrop-blur-[1px]"
            onClick={closeEvidence}
            aria-hidden="true"
          />
          <motion.aside
            key="panel"
            role="dialog"
            aria-modal="true"
            aria-label={evidenceMetric ? `Evidence for ${evidenceMetric.name}` : "Metric evidence"}
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "tween", duration: 0.2, ease: "easeOut" }}
            className="fixed right-0 top-0 bottom-0 z-50 flex w-full max-w-[460px] flex-col border-l border-[#C7AD80]/50 bg-[#FFFFFF] shadow-2xl"
          >
            <div className="flex items-start justify-between gap-3 bg-[#101C2B] border-b border-[#C7AD80]/40 px-5 py-4">
              <div>
                <div className="flex items-center gap-2 mb-1.5">
                  <Badge tone="champagne">Evidence Traceability</Badge>
                  {evidenceMetric && <span className="text-[10.5px] uppercase tracking-[0.1em] text-[#B6C4D4]">{evidenceMetric.category}</span>}
                </div>
                <h2 className="text-[15.5px] font-semibold text-white leading-snug">
                  {evidenceMetric ? evidenceMetric.name : evidenceMetricId}
                </h2>
              </div>
              <button
                type="button"
                onClick={closeEvidence}
                aria-label="Close evidence drawer"
                className="p-1.5 text-[#B6C4D4] hover:text-white transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5 text-[12.5px]">
              {!evidenceMetric ? (
                <p className="text-[#5C6B7C]">Retrieving metric metadata from the validated catalog...</p>
              ) : (
                <>
                  <section>
                    <div className="flex items-center gap-1.5 eyebrow text-[#5C6B7C] mb-1.5">
                      <BookOpen className="h-3.5 w-3.5" />
                      Definition
                    </div>
                    <p className="text-[#101C2B] leading-relaxed">{evidenceMetric.definition}</p>
                  </section>

                  <section>
                    <div className="flex items-center gap-1.5 eyebrow text-[#5C6B7C] mb-1.5">
                      <Sigma className="h-3.5 w-3.5" />
                      Calculation Formula
                    </div>
                    <div className="border-l-2 border-[#C7AD80] bg-[#F4F3EF] px-3.5 py-3 font-mono text-[11.5px] text-[#101C2B] leading-relaxed">
                      {evidenceMetric.formula}
                    </div>
                  </section>

                  <section className="divide-y divide-[#E9E6DE] border-y border-[#DDD9CE]">
                    <div className="py-3">
                      <div className="flex items-center gap-1.5 eyebrow text-[#5C6B7C] mb-1">
                        <Database className="h-3.5 w-3.5" />
                        Source Table / SQL Reference
                      </div>
                      <p className="text-[12px] text-[#101C2B] font-mono break-words">{evidenceMetric.source}</p>
                    </div>

                    <div className="py-3">
                      <div className="eyebrow text-[#5C6B7C] mb-1">Observation Period</div>
                      <p className="text-[#101C2B]">{evidenceMetric.observation_period}</p>
                    </div>

                    <div className="py-3">
                      <div className="eyebrow text-[#5C6B7C] mb-1">Numerator / Denominator</div>
                      <p className="text-[#101C2B]">{evidenceMetric.denominator}</p>
                    </div>

                    <div className="py-3">
                      <div className="flex items-center gap-1.5 eyebrow text-[#5C6B7C] mb-1.5">
                        <Filter className="h-3.5 w-3.5" />
                        Applied Analytical Scope
                      </div>
                      <dl className="text-[12px] text-[#26384A] space-y-1">
                        <div className="flex justify-between gap-3">
                          <dt className="text-[#5C6B7C]">Period</dt>
                          <dd className="font-mono tabular-nums">{filters.startDate} → {filters.endDate}</dd>
                        </div>
                        <div className="flex justify-between gap-3">
                          <dt className="text-[#5C6B7C]">Markets</dt>
                          <dd>{filters.cities.length ? filters.cities.join(", ") : "All 4 markets"}</dd>
                        </div>
                        <div className="flex justify-between gap-3">
                          <dt className="text-[#5C6B7C]">Refund Basis</dt>
                          <dd className="text-right">{SCENARIO_LABEL[filters.scenario]}</dd>
                        </div>
                      </dl>
                    </div>
                  </section>

                  <section>
                    <div className="eyebrow text-[#5C6B7C] mb-1">Refund Accounting Note</div>
                    <p className="text-[#26384A] leading-relaxed">{evidenceMetric.refund_scenario_note}</p>
                  </section>

                  <section className="border-l-2 border-[#216B53] bg-[#EAF3EF]/70 px-3.5 py-3">
                    <div className="flex items-center gap-1.5 eyebrow text-[#1A5844] mb-1">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Validation Reference
                    </div>
                    <p className="text-[12px] text-[#1A5844] font-medium">{evidenceMetric.validation_reference}</p>
                  </section>

                  <section className="border-l-2 border-[#946C29] bg-[#F8F2E6]/80 px-3.5 py-3">
                    <div className="flex items-center gap-1.5 eyebrow text-[#73521A] mb-1">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Methodological Limitations
                    </div>
                    <p className="text-[12px] text-[#664818] leading-relaxed">{evidenceMetric.limitations}</p>
                  </section>
                </>
              )}
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
