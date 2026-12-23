import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  BookOpen,
  Compass,
  Download,
  FileSearch,
  FlaskConical,
  Layers,
  Presentation,
  Search,
  ShieldCheck,
  Sliders,
  Sparkles,
} from "lucide-react";
import { useApp } from "../context/AppContext";
import { api } from "../services/api";
import { cn } from "../services/format";

interface PaletteItem {
  id: string;
  group: string;
  label: string;
  sublabel?: string;
  icon: typeof Compass;
  keywords: string;
  action: () => void;
}

export function CommandPalette() {
  const {
    commandPaletteOpen,
    setCommandPaletteOpen,
    setPresentationOpen,
    metricsCatalog,
    openEvidence,
    setPendingPreset,
    showToast,
  } = useApp();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const answersQuery = useQuery({
    queryKey: ["business-answers"],
    queryFn: api.businessAnswers,
    staleTime: 60 * 60 * 1000,
    enabled: commandPaletteOpen,
  });

  const presetsQuery = useQuery({
    queryKey: ["simulator-baseline"],
    queryFn: api.simulatorBaseline,
    staleTime: 60 * 60 * 1000,
    enabled: commandPaletteOpen,
  });

  useEffect(() => {
    if (commandPaletteOpen) {
      setQuery("");
      setActiveIdx(0);
      window.setTimeout(() => inputRef.current?.focus(), 40);
    }
  }, [commandPaletteOpen]);

  const items = useMemo<PaletteItem[]>(() => {
    const closeAnd = (fn: () => void) => () => {
      setCommandPaletteOpen(false);
      fn();
    };

    const navItems: PaletteItem[] = [
      { id: "nav-home", group: "Navigation", label: "Executive Overview", sublabel: "Command Centre", icon: Compass, keywords: "home command centre executive summary assessment", action: closeAnd(() => navigate("/")) },
      { id: "nav-prio", group: "Navigation", label: "Strategic Priorities", sublabel: "Command Centre · Decision Queue", icon: Layers, keywords: "priorities decision queue exposure actions", action: closeAnd(() => navigate("/priorities")) },
      { id: "nav-fin", group: "Navigation", label: "Financial Viability Analysis", sublabel: "Business Intelligence", icon: Layers, keywords: "financial statement waterfall revenue cost break-even", action: closeAnd(() => navigate("/financials")) },
      { id: "nav-mkt", group: "Navigation", label: "Regional Performance Intelligence", sublabel: "Business Intelligence · Viability Matrix", icon: Layers, keywords: "regional matrix city bengaluru mumbai gurugram hyderabad store heatmap", action: closeAnd(() => navigate("/markets")) },
      { id: "nav-ops", group: "Navigation", label: "Consumer & Operational Analytics", sublabel: "Business Intelligence", icon: Layers, keywords: "consumer repeat sla on-time refund delivery speed", action: closeAnd(() => navigate("/operations")) },
      { id: "nav-exp", group: "Navigation", label: "Experimental Evidence & Policy Evaluation", sublabel: "Decision Lab", icon: FlaskConical, keywords: "ab test experiment free delivery lift p-value forest plot cuped", action: closeAnd(() => navigate("/experiment")) },
      { id: "nav-sim", group: "Navigation", label: "Strategic Scenario Modelling", sublabel: "Decision Lab", icon: Sliders, keywords: "scenario simulator sensitivity surface model preset", action: closeAnd(() => navigate("/simulator")) },
      { id: "nav-fc", group: "Navigation", label: "Predictive Demand Intelligence", sublabel: "Decision Lab · 7d/14d Forecasts", icon: Sparkles, keywords: "forecast demand predictive backtest gbr wape break-even risk", action: closeAnd(() => navigate("/forecasting")) },
      { id: "nav-opt", group: "Navigation", label: "Strategy & Capital Allocation", sublabel: "Decision Lab · Constrained Optimizer", icon: Compass, keywords: "optimizer pareto capital allocation break-even strategy portfolio slsqp", action: closeAnd(() => navigate("/strategy")) },
      { id: "nav-di", group: "Navigation", label: "Decision Intelligence", sublabel: "Decision Lab · Explainable MCDA & Regret", icon: Layers, keywords: "decision intelligence explainable mcda shapley regret risk roadmap action plan", action: closeAnd(() => navigate("/decision-intelligence")) },
      { id: "nav-ri", group: "Navigation", label: "Research Intelligence", sublabel: "Research · Evidence-Grounded AI Terminal", icon: FileSearch, keywords: "ai research analyst evidence ask question cite sql", action: closeAnd(() => navigate("/research")) },
      { id: "nav-cfo", group: "Navigation", label: "CFO Strategic Decision Memorandum", sublabel: "Research · A4 PDF & Action Plan", icon: BookOpen, keywords: "cfo memo memorandum recommendation pdf executive decision", action: closeAnd(() => navigate("/cfo-memo")) },
      { id: "nav-ans", group: "Navigation", label: "Analytical Research Dossier (Q1–Q12)", sublabel: "Research", icon: BookOpen, keywords: "research dossier business questions q1 q6 q12 official sql", action: closeAnd(() => navigate("/business-answers")) },
      { id: "nav-met", group: "Navigation", label: "Metric Evidence Catalog", sublabel: "Research", icon: FileSearch, keywords: "metric evidence formula denominator catalog", action: closeAnd(() => navigate("/research/metrics")) },
      { id: "nav-gov", group: "Navigation", label: "Data Integrity & Governance", sublabel: "Governance", icon: ShieldCheck, keywords: "integrity lineage methodology validation sha256 utc duplicate", action: closeAnd(() => navigate("/data-methodology")) },
    ];

    const actions: PaletteItem[] = [
      {
        id: "act-present",
        group: "Actions",
        label: "Launch Executive Presentation Mode",
        sublabel: "Guided 6-slide live walkthrough",
        icon: Presentation,
        keywords: "presentation walkthrough slides executive deck",
        action: closeAnd(() => setPresentationOpen(true)),
      },
      {
        id: "act-export",
        group: "Actions",
        label: "Export Official Answers CSV",
        sublabel: "Download validated 12-question answer table",
        icon: Download,
        keywords: "export download csv analytical brief answers",
        action: closeAnd(() => {
          const a = document.createElement("a");
          a.href = api.businessAnswersCsvUrl;
          a.download = "business_questions_answer_table.csv";
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          showToast("Exporting official business answers CSV");
        }),
      },
    ];

    const presetItems: PaletteItem[] = Object.keys(presetsQuery.data?.presets ?? {}).map((name) => ({
      id: `preset-${name}`,
      group: "Scenario Presets",
      label: name,
      sublabel: "Load into Strategic Scenario Modelling",
      icon: Sparkles,
      keywords: `preset scenario ${name}`,
      action: closeAnd(() => {
        setPendingPreset(name);
        navigate("/simulator");
      }),
    }));

    const answerItems: PaletteItem[] = (answersQuery.data?.answers ?? []).map((a) => ({
      id: `q-${a.question_id}`,
      group: "Official Business Questions",
      label: `${a.question_id}: ${a.final_answer}`,
      sublabel: a.official_question,
      icon: BookOpen,
      keywords: `${a.question_id} ${a.official_question} ${a.final_answer}`,
      action: closeAnd(() => navigate(`/business-answers?q=${encodeURIComponent(a.question_id)}`)),
    }));

    const metricItems: PaletteItem[] = metricsCatalog.map((m) => ({
      id: `metric-${m.id}`,
      group: "Metric Evidence",
      label: m.name,
      sublabel: m.category,
      icon: FileSearch,
      keywords: `${m.name} ${m.category} ${m.formula} ${m.id}`,
      action: closeAnd(() => openEvidence(m.id)),
    }));

    return [...navItems, ...actions, ...presetItems, ...answerItems, ...metricItems];
  }, [answersQuery.data, metricsCatalog, navigate, openEvidence, presetsQuery.data, setCommandPaletteOpen, setPendingPreset, setPresentationOpen, showToast]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items.slice(0, 18);
    return items
      .filter(
        (i) =>
          i.label.toLowerCase().includes(q) ||
          (i.sublabel ?? "").toLowerCase().includes(q) ||
          i.keywords.toLowerCase().includes(q) ||
          i.group.toLowerCase().includes(q)
      )
      .slice(0, 24);
  }, [items, query]);

  useEffect(() => {
    setActiveIdx(0);
  }, [query]);

  const grouped = useMemo(() => {
    const map = new Map<string, PaletteItem[]>();
    filtered.forEach((item) => {
      const list = map.get(item.group) ?? [];
      list.push(item);
      map.set(item.group, list);
    });
    return Array.from(map.entries());
  }, [filtered]);

  const onInputKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIdx((i) => Math.min(i + 1, Math.max(0, filtered.length - 1)));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIdx((i) => Math.max(0, i - 1));
    } else if (e.key === "Enter" && filtered[activeIdx]) {
      e.preventDefault();
      filtered[activeIdx].action();
    }
  };

  let runningIndex = -1;

  return (
    <AnimatePresence>
      {commandPaletteOpen && (
        <>
          <motion.div
            key="cmd-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.14 }}
            className="fixed inset-0 z-50 bg-[#101C2B]/45 backdrop-blur-[1px]"
            onClick={() => setCommandPaletteOpen(false)}
          />
          <motion.div
            key="cmd-dialog"
            role="dialog"
            aria-modal="true"
            aria-label="Command palette"
            initial={{ opacity: 0, scale: 0.99, y: -6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.99, y: -6 }}
            transition={{ duration: 0.14 }}
            className="fixed left-1/2 top-[12vh] z-50 w-[92vw] max-w-[600px] -translate-x-1/2 overflow-hidden border border-[#C7AD80]/60 bg-white shadow-2xl"
          >
            <div className="flex items-center gap-2.5 bg-[#101C2B] px-4 py-3 text-white">
              <Search className="h-4 w-4 text-[#C7AD80] shrink-0" />
              <input
                ref={inputRef}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={onInputKeyDown}
                placeholder="Navigate workspace, search Q1–Q12, metric evidence, or launch presentation..."
                className="w-full bg-transparent text-[13px] text-white placeholder:text-[#9EB0C4] focus:outline-none"
              />
              <kbd className="hidden sm:inline-block border border-white/20 px-1.5 py-0.5 text-[10px] font-mono text-[#DFD0B4]">
                ESC
              </kbd>
            </div>
            <div className="max-h-[400px] overflow-y-auto p-2 bg-white">
              {grouped.length === 0 ? (
                <div className="py-10 text-center text-[13px] text-[#5C6B7C]">
                  No matching entries for &ldquo;{query}&rdquo;.
                </div>
              ) : (
                grouped.map(([group, groupItems]) => (
                  <div key={group} className="mb-2 last:mb-0">
                    <div className="px-2.5 py-1 eyebrow text-[#687789]">{group}</div>
                    {groupItems.map((item) => {
                      runningIndex += 1;
                      const idx = runningIndex;
                      const active = idx === activeIdx;
                      const Icon = item.icon;
                      return (
                        <button
                          key={item.id}
                          type="button"
                          onMouseEnter={() => setActiveIdx(idx)}
                          onClick={item.action}
                          className={cn(
                            "flex w-full items-center justify-between gap-3 px-2.5 py-2 text-left transition-colors",
                            active ? "bg-[#F4F3EF] text-[#101C2B]" : "text-[#26384A] hover:bg-[#F4F3EF]/70"
                          )}
                        >
                          <div className="flex items-center gap-2.5 min-w-0">
                            <Icon className={cn("h-4 w-4 shrink-0", active ? "text-[#101C2B]" : "text-[#687789]")} />
                            <div className="min-w-0">
                              <div className="text-[13px] font-medium truncate">{item.label}</div>
                              {item.sublabel && (
                                <div className="text-[11px] text-[#5C6B7C] truncate">{item.sublabel}</div>
                              )}
                            </div>
                          </div>
                          {active && <ArrowRight className="h-3.5 w-3.5 text-[#825D1F] shrink-0" />}
                        </button>
                      );
                    })}
                  </div>
                ))
              )}
            </div>
            <div className="flex items-center justify-between border-t border-[#DDD9CE] bg-[#F4F3EF] px-4 py-2 text-[11px] text-[#5C6B7C]">
              <span>↑ ↓ Navigate · Enter Select</span>
              <span className="font-mono">Ctrl+K / ⌘K</span>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
