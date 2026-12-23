import { useMemo } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Info } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { buildDecisionQueue } from "../services/decisionQueue";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";

export function StrategicPrioritiesPage() {
  const { filters } = useApp();

  const ovQ = useQuery({
    queryKey: ["overview", filters.startDate, filters.endDate, "", filters.scenario],
    queryFn: () => api.overview({ ...filters, cities: [], stores: [] }),
  });
  const mktQ = useQuery({
    queryKey: ["markets", filters.startDate, filters.endDate, "", "", filters.scenario],
    queryFn: () => api.markets({ ...filters, cities: [], stores: [] }),
  });
  const finQ = useQuery({
    queryKey: ["financials", filters.startDate, filters.endDate, "", "", "night", filters.scenario],
    queryFn: () => api.financials({ ...filters, cities: [], stores: [] }, "night"),
  });
  const expQ = useQuery({
    queryKey: ["experiment"],
    queryFn: api.experiment,
    staleTime: 30 * 60 * 1000,
  });

  const queue = useMemo(
    () =>
      buildDecisionQueue({
        overview: ovQ.data,
        markets: mktQ.data,
        experiment: expQ.data,
        financials: finQ.data,
      }),
    [ovQ.data, mktQ.data, expQ.data, finQ.data]
  );

  if (ovQ.isLoading || mktQ.isLoading || expQ.isLoading || finQ.isLoading) return <PageLoading />;
  if (ovQ.isError) return <ErrorState message={(ovQ.error as Error).message} />;

  return (
    <div className="space-y-6">
      <div className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80] p-6">
        <div className="eyebrow text-[#C7AD80] mb-1.5">Command Centre · Strategic Agenda</div>
        <h2 className="text-[22px] sm:text-[26px] font-semibold tracking-tight">
          Evidence-Driven Decision Queue ({queue.length} active priorities)
        </h2>
        <p className="mt-2 text-[13px] text-[#CBD5E1] max-w-3xl leading-relaxed">
          Every item is derived from validated API outputs using transparent rule-based classifications — no proprietary risk scores, and no recommendations imply approved company policies.
        </p>
      </div>

      {/* Documented priority rules */}
      <div className="border-l-2 border-[#946C29] bg-[#F8F2E6]/70 px-4 py-3 text-[12px] text-[#664818] flex items-start gap-2">
        <Info className="h-4 w-4 shrink-0 mt-0.5 text-[#825D1F]" />
        <span>
          <strong>Priority classification rules:</strong> <em>Critical</em> = statistically significant negative ITT variable contribution delta (p &lt; 0.05). <em>High</em> = volume gap to continuous break-even ≥ 20% OR single market accounts for ≥ 30% of negative city contribution. <em>Investigate</em> = night refund GMV rate ≥ 2.0% OR night AOV trails daytime by ≥ 15%.
        </span>
      </div>

      {/* Queue Items */}
      <div className="space-y-4">
        {queue.map((item) => (
          <Sheet key={item.id} className="p-0 overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E9E6DE] bg-[#FAF9F6] px-5 py-3">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="font-mono text-[11px] font-semibold text-[#5C6B7C]">{item.id}</span>
                <Badge
                  tone={
                    item.priority === "Critical"
                      ? "negative"
                      : item.priority === "High"
                        ? "warning"
                        : "neutral"
                  }
                >
                  {item.priority}
                </Badge>
                <h3 className="text-[14.5px] font-semibold text-[#101C2B]">{item.title}</h3>
              </div>
              <Link
                to={item.targetPath}
                className="inline-flex items-center gap-1.5 border border-[#101C2B] bg-[#101C2B] px-3 py-1 text-[11.5px] font-medium text-white hover:bg-[#26384A] transition-colors"
              >
                {item.targetLabel} <ArrowRight className="h-3 w-3" />
              </Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-[#E9E6DE] text-[12.5px]">
              <div className="p-4">
                <div className="eyebrow text-[#5C6B7C] mb-1">Quantitative Exposure</div>
                <div className="font-semibold text-[#101C2B] tabular-nums leading-snug">{item.exposure}</div>
                <div className="text-[11px] text-[#687789] mt-1">{item.priorityRule}</div>
              </div>
              <div className="p-4">
                <div className="eyebrow text-[#5C6B7C] mb-1">Supporting Evidence</div>
                <p className="text-[#26384A] leading-relaxed">{item.evidence}</p>
              </div>
              <div className="p-4">
                <div className="eyebrow text-[#825D1F] mb-1">Known Uncertainty</div>
                <p className="text-[#5C6B7C] leading-relaxed">{item.uncertainty}</p>
              </div>
              <div className="p-4">
                <div className="eyebrow text-[#216B53] mb-1">Proposed Investigation</div>
                <p className="text-[#101C2B] leading-relaxed">{item.proposedAction}</p>
              </div>
            </div>
          </Sheet>
        ))}
      </div>

      <Sheet>
        <SectionHeader
          eyebrow="Analytical Boundary"
          title="Scope Note"
          subtitle="All monetary figures above reflect Scenario A unless explicitly overridden in the analytical scope bar. Contribution margin excludes corporate overhead, marketing, technology, and taxes."
        />
      </Sheet>
    </div>
  );
}
