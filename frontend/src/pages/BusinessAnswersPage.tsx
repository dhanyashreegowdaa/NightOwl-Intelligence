import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Check, ChevronDown, ChevronUp, Code2, Copy, Download, Lock, Search } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { cn } from "../services/format";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";

export function BusinessAnswersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { showToast } = useApp();
  const [query, setQuery] = useState("");
  const [expandedId, setExpandedId] = useState<string | null>(searchParams.get("q") || "Q1");
  const [showSql, setShowSql] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const viewMode = searchParams.get("view") === "ledger" ? "ledger" : "dossier";

  const q = useQuery({
    queryKey: ["business-answers"],
    queryFn: api.businessAnswers,
    staleTime: 60 * 60 * 1000,
  });

  useEffect(() => {
    const paramQ = searchParams.get("q");
    if (paramQ) setExpandedId(paramQ);
  }, [searchParams]);

  const filtered = useMemo(() => {
    const list = q.data?.answers ?? [];
    const s = query.trim().toLowerCase();
    if (!s) return list;
    return list.filter(
      (a) =>
        a.question_id.toLowerCase().includes(s) ||
        a.official_question.toLowerCase().includes(s) ||
        a.final_answer.toLowerCase().includes(s) ||
        a.breakdown.toLowerCase().includes(s)
    );
  }, [q.data, query]);

  const copyAnswer = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      showToast(`Copied ${id} executive answer`);
      window.setTimeout(() => setCopiedId(null), 1800);
    } catch {
      showToast("Clipboard unavailable in this browser context", "warning");
    }
  };

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;

  return (
    <div className="space-y-5">
      {/* Research Dossier Header */}
      <div className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80] p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="champagne">Official Scope · Fixed</Badge>
            <span className="inline-flex items-center gap-1 text-[11px] text-[#B6C4D4]">
              <Lock className="h-3 w-3" /> {q.data?.count ?? 12} Competition Questions (Verbatim)
            </span>
          </div>
          <h2 className="text-[20px] font-semibold tracking-tight">Analytical Research Dossier</h2>
          <p className="text-[12px] text-[#CBD5E1]">
            Loaded live from validated DuckDB table <code className="font-mono text-[#DFD0B4]">business_questions_answers</code>. Global filters never alter official answers.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => setSearchParams(viewMode === "ledger" ? {} : { view: "ledger" })}
            className="border border-white/25 px-3 py-1.5 text-[11.5px] font-medium text-[#F4F3EF] hover:border-[#C7AD80]"
          >
            {viewMode === "ledger" ? "Dossier View" : "Ledger Table"}
          </button>
          <a
            href={api.businessAnswersCsvUrl}
            download="business_questions_answer_table.csv"
            onClick={() => showToast("Exporting official answers CSV")}
            className="inline-flex items-center gap-1.5 bg-[#C7AD80] px-3 py-1.5 text-[11.5px] font-semibold text-[#101C2B] hover:bg-[#DFD0B4]"
          >
            <Download className="h-3.5 w-3.5" /> Export Analytical Brief CSV
          </a>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="h-4 w-4 text-[#5C6B7C] absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by identifier (e.g., Q6), keyword, or figure..."
          className="w-full border border-[#DDD9CE] bg-white pl-9 pr-4 py-2.5 text-[13px] focus:border-[#101C2B] focus:outline-none"
        />
      </div>

      {viewMode === "ledger" ? (
        <Sheet className="overflow-x-auto">
          <SectionHeader eyebrow="Summary Schedule" title="Official Competition Answer Ledger" subtitle="Click any row to inspect full methodology & SQL" />
          <table className="w-full text-[12px] min-w-[780px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-2 font-semibold">ID</th>
                <th className="py-2 px-2 font-semibold">Official Question</th>
                <th className="py-2 px-2 font-semibold">Executive Answer</th>
                <th className="py-2 px-2 font-semibold">Scope</th>
                <th className="py-2 pl-2 text-center font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {filtered.map((a) => (
                <tr
                  key={a.question_id}
                  onClick={() => {
                    setExpandedId(a.question_id);
                    setSearchParams({ q: a.question_id });
                  }}
                  className="cursor-pointer hover:bg-[#F4F3EF]"
                >
                  <td className="py-2.5 pr-2 font-mono font-semibold text-[#101C2B]">{a.question_id}</td>
                  <td className="py-2.5 px-2 text-[#26384A] max-w-[340px]">{a.official_question}</td>
                  <td className="py-2.5 px-2 font-semibold tabular-nums text-[#101C2B]">{a.final_answer}</td>
                  <td className="py-2.5 px-2 text-[#5C6B7C] text-[11px]">{a.date_scope}</td>
                  <td className="py-2.5 pl-2 text-center">
                    <Badge tone={a.validation_status === "PASS" ? "positive" : "warning"}>{a.validation_status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Sheet>
      ) : (
        <div className="space-y-3">
          {filtered.map((a) => {
            const isOpen = expandedId === a.question_id;
            const sqlVisible = !!showSql[a.question_id];
            return (
              <Sheet key={a.question_id} className="p-0 overflow-hidden">
                <button
                  type="button"
                  onClick={() => setExpandedId(isOpen ? null : a.question_id)}
                  className="w-full flex items-start justify-between gap-4 px-5 py-4 text-left hover:bg-[#FAF9F6] transition-colors"
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="brand">{a.question_id}</Badge>
                      <Badge tone={a.validation_status === "PASS" ? "positive" : "warning"}>{a.validation_status}</Badge>
                      <span className="text-[11px] text-[#5C6B7C] tabular-nums">{a.date_scope}</span>
                    </div>
                    <div className="text-[13.5px] font-medium text-[#26384A] leading-snug">{a.official_question}</div>
                    <div className="text-[15.5px] font-semibold text-[#101C2B] tabular-nums pt-0.5">{a.final_answer}</div>
                  </div>
                  <div className="shrink-0 text-[#5C6B7C] mt-1">
                    {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </div>
                </button>

                {isOpen && (
                  <div className="border-t border-[#E9E6DE] bg-[#FAF9F6] px-5 py-4 space-y-4 text-[12.5px]">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="border border-[#DDD9CE] bg-white p-3.5">
                        <div className="eyebrow text-[#5C6B7C] mb-1">Supporting Breakdown</div>
                        <p className="text-[#101C2B] leading-relaxed whitespace-pre-wrap">{a.breakdown || "—"}</p>
                      </div>
                      <div className="border border-[#DDD9CE] bg-white p-3.5">
                        <div className="eyebrow text-[#5C6B7C] mb-1">Numerator / Denominator</div>
                        <p className="text-[#101C2B] leading-relaxed">{a.numerator_denominator || "—"}</p>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <div className="eyebrow text-[#5C6B7C] mb-1">Calculation Methodology</div>
                        <p className="text-[#26384A] leading-relaxed">{a.calculation_explanation}</p>
                      </div>
                      <div>
                        <div className="eyebrow text-[#5C6B7C] mb-1">Analytical Interpretation</div>
                        <p className="text-[#26384A] leading-relaxed">{a.business_interpretation}</p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-[#DDD9CE]">
                      <div className="text-[11px] text-[#5C6B7C] font-mono">
                        Source: {a.data_source} · {a.sql_file_path}
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => copyAnswer(a.question_id, `${a.question_id}: ${a.final_answer} — ${a.breakdown}`)}
                          className="inline-flex items-center gap-1 border border-[#DDD9CE] bg-white px-2.5 py-1 text-[11.5px] font-medium text-[#101C2B] hover:border-[#101C2B]"
                        >
                          {copiedId === a.question_id ? <Check className="h-3.5 w-3.5 text-[#216B53]" /> : <Copy className="h-3.5 w-3.5" />}
                          {copiedId === a.question_id ? "Copied" : "Copy Answer"}
                        </button>
                        <button
                          type="button"
                          onClick={() => setShowSql((prev) => ({ ...prev, [a.question_id]: !prev[a.question_id] }))}
                          className={cn(
                            "inline-flex items-center gap-1 border px-2.5 py-1 text-[11.5px] font-medium",
                            sqlVisible ? "border-[#101C2B] bg-[#101C2B] text-white" : "border-[#DDD9CE] bg-white text-[#101C2B] hover:border-[#101C2B]"
                          )}
                        >
                          <Code2 className="h-3.5 w-3.5" /> {sqlVisible ? "Hide SQL" : "Inspect SQL"}
                        </button>
                      </div>
                    </div>

                    {sqlVisible && (
                      <pre className="overflow-x-auto border border-[#101C2B] bg-[#101C2B] p-4 text-[11.5px] font-mono text-[#E2E8F0] leading-relaxed">
                        {a.sql_query}
                      </pre>
                    )}
                  </div>
                )}
              </Sheet>
            );
          })}
          {filtered.length === 0 && (
            <Sheet className="py-10 text-center text-[13px] text-[#5C6B7C]">
              No official business question matches &ldquo;{query}&rdquo;.
            </Sheet>
          )}
        </div>
      )}
    </div>
  );
}
