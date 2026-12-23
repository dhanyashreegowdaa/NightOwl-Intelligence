import { useMemo, useState } from "react";
import { ArrowUpRight, Search } from "lucide-react";
import { useApp } from "../context/AppContext";
import { Badge, SectionHeader, Sheet } from "../components/ui";

export function MetricEvidencePage() {
  const { metricsCatalog, openEvidence } = useApp();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");

  const categories = useMemo(
    () => ["All", ...Array.from(new Set(metricsCatalog.map((m) => m.category)))],
    [metricsCatalog]
  );

  const filtered = useMemo(() => {
    const s = query.trim().toLowerCase();
    return metricsCatalog.filter((m) => {
      const catOk = category === "All" || m.category === category;
      if (!catOk) return false;
      if (!s) return true;
      return (
        m.name.toLowerCase().includes(s) ||
        m.formula.toLowerCase().includes(s) ||
        m.source.toLowerCase().includes(s) ||
        m.definition.toLowerCase().includes(s)
      );
    });
  }, [metricsCatalog, query, category]);

  return (
    <div className="space-y-5">
      <div className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80] p-5">
        <div className="eyebrow text-[#C7AD80] mb-1">Research · Evidence Traceability</div>
        <h2 className="text-[20px] font-semibold tracking-tight">
          Metric Evidence Catalog ({metricsCatalog.length} validated definitions)
        </h2>
        <p className="mt-1.5 text-[12.5px] text-[#CBD5E1]">
          Click any metric row to open its full contextual Evidence Traceability drawer including formulas, denominators, validation references, and limitations.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="h-4 w-4 text-[#5C6B7C] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by metric name, formula, or SQL source..."
            className="w-full border border-[#DDD9CE] bg-white pl-9 pr-4 py-2 text-[12.5px] focus:border-[#101C2B] focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap gap-1">
          {categories.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCategory(c)}
              className={`border px-2.5 py-1.5 text-[11.5px] font-medium transition-colors ${
                category === c
                  ? "border-[#101C2B] bg-[#101C2B] text-white"
                  : "border-[#DDD9CE] bg-white text-[#26384A] hover:border-[#101C2B]"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <Sheet className="overflow-x-auto">
        <SectionHeader eyebrow="Traceability Index" title="Validated Metric Registry" />
        <table className="w-full text-[12px] min-w-[760px]">
          <thead>
            <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
              <th className="py-2 pr-3 font-semibold">Metric</th>
              <th className="py-2 px-2 font-semibold">Domain</th>
              <th className="py-2 px-2 font-semibold">Formula</th>
              <th className="py-2 px-2 font-semibold">Validation Ref</th>
              <th className="py-2 pl-2 text-right font-semibold">Inspect</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#ECEAE2]">
            {filtered.map((m) => (
              <tr
                key={m.id}
                onClick={() => openEvidence(m.id)}
                className="cursor-pointer hover:bg-[#F4F3EF] transition-colors"
              >
                <td className="py-2.5 pr-3 font-semibold text-[#101C2B]">{m.name}</td>
                <td className="py-2.5 px-2"><Badge>{m.category}</Badge></td>
                <td className="py-2.5 px-2 font-mono text-[11px] text-[#26384A] max-w-[340px] truncate">{m.formula}</td>
                <td className="py-2.5 px-2 text-[#5C6B7C] text-[11px]">{m.validation_reference}</td>
                <td className="py-2.5 pl-2 text-right text-[#825D1F]">
                  <ArrowUpRight className="h-4 w-4 inline" />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Sheet>
    </div>
  );
}
