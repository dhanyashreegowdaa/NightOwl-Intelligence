import { useEffect, useRef, useState, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import {
  ChevronDown,
  Lock,
  Menu,
  Presentation,
  RotateCcw,
  Search,
  X,
} from "lucide-react";
import { BrandMark } from "./BrandMark";
import { Badge } from "./ui";
import { EvidenceDrawer } from "./EvidenceDrawer";
import { CommandPalette } from "./CommandPalette";
import { PresentationMode } from "./PresentationMode";
import { useApp } from "../context/AppContext";
import { api } from "../services/api";
import { cn } from "../services/format";
import type { ExperimentGroup, RefundScenario } from "../types/api";

interface SubLink {
  to: string;
  label: string;
  description: string;
}

interface NavGroup {
  id: string;
  label: string;
  defaultTo: string;
  matches: string[];
  items: SubLink[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    id: "command",
    label: "Command Centre",
    defaultTo: "/",
    matches: ["/", "/priorities"],
    items: [
      { to: "/", label: "Executive Overview", description: "Primary viability assessment & decision summary" },
      { to: "/priorities", label: "Strategic Priorities", description: "Evidence-backed decision queue & exposures" },
    ],
  },
  {
    id: "bi",
    label: "Business Intelligence",
    defaultTo: "/financials",
    matches: ["/financials", "/markets", "/operations"],
    items: [
      { to: "/financials", label: "Financial Viability Analysis", description: "Expandable statement, hourly & break-even" },
      { to: "/markets", label: "Regional Performance Intelligence", description: "Viability matrix, city & store drill-down" },
      { to: "/operations", label: "Consumer & Operational Analytics", description: "Frequency, SLA attainment & refund exposure" },
    ],
  },
  {
    id: "lab",
    label: "Decision Lab",
    defaultTo: "/experiment",
    matches: ["/experiment", "/simulator", "/forecasting", "/strategy", "/decision-intelligence"],
    items: [
      { to: "/decision-intelligence", label: "Decision Intelligence", description: "Explainable MCDA recommendation, regret & 90-day roadmap" },
      { to: "/experiment", label: "Experimental Evidence & Policy Evaluation", description: "42,000-user ITT research dossier" },
      { to: "/simulator", label: "Strategic Scenario Modelling", description: "Interactive sensitivity surface & policy compare" },
      { to: "/forecasting", label: "Predictive Demand Intelligence", description: "Backtested 7d/14d store-night demand & risk outlook" },
      { to: "/strategy", label: "Strategy & Capital Allocation", description: "Constrained optimization, Pareto frontier & portfolio" },
    ],
  },
  {
    id: "research",
    label: "Research",
    defaultTo: "/research",
    matches: ["/research", "/business-answers", "/cfo-memo"],
    items: [
      { to: "/research", label: "Research Intelligence", description: "Evidence-grounded AI research terminal" },
      { to: "/cfo-memo", label: "CFO Memorandum", description: "Executive recommendation, action plan & A4 PDF" },
      { to: "/business-answers", label: "Analytical Research Dossier", description: "All 12 official competition questions & SQL" },
      { to: "/business-answers?view=ledger", label: "Official Business Questions", description: "Structured ledger & CSV export" },
      { to: "/research/metrics", label: "Metric Evidence", description: "Complete formula & source traceability catalog" },
    ],
  },
  {
    id: "governance",
    label: "Governance",
    defaultTo: "/data-methodology",
    matches: ["/data-methodology"],
    items: [
      { to: "/data-methodology?tab=integrity", label: "Data Integrity", description: "Raw-to-clean reconciliation & checksums" },
      { to: "/data-methodology?tab=lineage", label: "Data Lineage", description: "Interactive source-to-warehouse flow" },
      { to: "/data-methodology?tab=methodology", label: "Methodology", description: "Accounting definitions & assumptions" },
      { to: "/data-methodology?tab=validation", label: "Validation & Limitations", description: "Loaded historical reports & caveats" },
    ],
  },
];

function getPageMeta(pathname: string, search: string): {
  section: string;
  title: string;
  fixedScope: boolean;
  showScopeControls: boolean;
} {
  if (pathname === "/") {
    return { section: "Command Centre", title: "Executive Overview", fixedScope: false, showScopeControls: true };
  }
  if (pathname.startsWith("/priorities")) {
    return { section: "Command Centre", title: "Strategic Priorities", fixedScope: false, showScopeControls: false };
  }
  if (pathname.startsWith("/financials")) {
    return { section: "Business Intelligence", title: "Financial Viability Analysis", fixedScope: false, showScopeControls: true };
  }
  if (pathname.startsWith("/markets")) {
    return { section: "Business Intelligence", title: "Regional Performance Intelligence", fixedScope: false, showScopeControls: true };
  }
  if (pathname.startsWith("/operations")) {
    return { section: "Business Intelligence", title: "Consumer & Operational Analytics", fixedScope: false, showScopeControls: true };
  }
  if (pathname.startsWith("/experiment")) {
    return { section: "Decision Lab", title: "Experimental Evidence & Policy Evaluation", fixedScope: true, showScopeControls: false };
  }
  if (pathname.startsWith("/simulator")) {
    return { section: "Decision Lab", title: "Strategic Scenario Modelling", fixedScope: false, showScopeControls: false };
  }
  if (pathname.startsWith("/forecasting")) {
    return { section: "Decision Lab", title: "Predictive Demand Intelligence", fixedScope: true, showScopeControls: false };
  }
  if (pathname.startsWith("/strategy")) {
    return { section: "Decision Lab", title: "Strategy & Capital Allocation", fixedScope: false, showScopeControls: false };
  }
  if (pathname.startsWith("/decision-intelligence")) {
    return { section: "Decision Lab", title: "Decision Intelligence", fixedScope: false, showScopeControls: false };
  }
  if (pathname.startsWith("/business-answers")) {
    const view = new URLSearchParams(search).get("view");
    return {
      section: "Research",
      title: view === "ledger" ? "Official Business Questions" : "Analytical Research Dossier",
      fixedScope: true,
      showScopeControls: false,
    };
  }
  if (pathname.startsWith("/cfo-memo")) {
    return { section: "Research", title: "CFO Strategic Decision Memorandum", fixedScope: true, showScopeControls: false };
  }
  if (pathname.startsWith("/research/metrics")) {
    return { section: "Research", title: "Metric Evidence Catalog", fixedScope: true, showScopeControls: false };
  }
  if (pathname === "/research") {
    return { section: "Research", title: "Research Intelligence", fixedScope: false, showScopeControls: false };
  }
  if (pathname.startsWith("/data-methodology")) {
    return { section: "Governance", title: "Data Integrity & Governance", fixedScope: true, showScopeControls: false };
  }
  return { section: "Command Centre", title: "Executive Overview", fixedScope: false, showScopeControls: true };
}

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navRef = useRef<HTMLDivElement | null>(null);

  const {
    filters,
    setStartDate,
    setEndDate,
    setWeek,
    setCities,
    setScenario,
    setExperimentGroup,
    resetFilters,
    hasActiveFilters,
    setCommandPaletteOpen,
    setPresentationOpen,
    toast,
  } = useApp();

  const filterOpts = useQuery({
    queryKey: ["filters"],
    queryFn: api.filters,
    staleTime: 60 * 60 * 1000,
  });

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });

  useEffect(() => {
    setOpenMenu(null);
    setMobileOpen(false);
  }, [pathname, search]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (navRef.current && !navRef.current.contains(e.target as Node)) {
        setOpenMenu(null);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const meta = getPageMeta(pathname, search);
  const cityOptions = filterOpts.data?.cities ?? ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"];
  const minDate = filterOpts.data?.min_date ?? "2026-08-03";
  const maxDate = filterOpts.data?.max_date ?? "2026-11-22";

  const isGroupActive = (g: NavGroup) =>
    g.matches.some((m) => (m === "/" ? pathname === "/" : pathname.startsWith(m)));

  return (
    <div className="min-h-screen w-full max-w-full overflow-x-hidden flex flex-col bg-[#F4F3EF] text-[#101C2B]">
      {/* Primary Midnight Navy Institutional Header */}
      <header className="sticky top-0 z-40 bg-[#101C2B] text-white border-b border-[#C7AD80]/55">
        <div className="mx-auto max-w-[1440px] px-3 sm:px-6 lg:px-5 xl:px-8 h-14 flex items-center justify-between gap-2 xl:gap-4 min-w-0">
          {/* Brand Identity */}
          <NavLink to="/" className="flex items-center gap-2.5 shrink-0 group">
            <BrandMark className="h-7 w-7" inverted />
            <div className="leading-none">
              <div className="text-[11.5px] xl:text-[12.5px] font-semibold tracking-[0.12em] uppercase text-white group-hover:text-[#DFD0B4] transition-colors whitespace-nowrap">
                NightOwl Intelligence
              </div>
              <div className="hidden xl:block text-[10px] tracking-[0.06em] text-[#B6C4D4] mt-0.5">
                Executive Decision Intelligence Platform
              </div>
            </div>
          </NavLink>

          {/* Horizontal Desktop Navigation */}
          <nav
            ref={navRef}
            aria-label="Primary navigation"
            className="hidden lg:flex items-center h-full gap-0.5 xl:gap-1 min-w-0"
          >
            {NAV_GROUPS.map((group) => {
              const active = isGroupActive(group);
              const isOpen = openMenu === group.id;
              return (
                <div
                  key={group.id}
                  className="relative h-full flex items-center"
                  onMouseEnter={() => setOpenMenu(group.id)}
                  onMouseLeave={() => setOpenMenu((cur) => (cur === group.id ? null : cur))}
                >
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    aria-haspopup="menu"
                    onClick={() => {
                      if (isOpen) navigate(group.defaultTo);
                      else setOpenMenu(group.id);
                    }}
                    className={cn(
                      "h-full px-2 xl:px-3 inline-flex items-center gap-1 text-[11.5px] xl:text-[12.5px] font-medium whitespace-nowrap border-b-2 transition-colors",
                      active
                        ? "border-[#C7AD80] text-white"
                        : "border-transparent text-[#CBD5E1] hover:text-white hover:border-white/25"
                    )}
                  >
                    {group.label}
                    <ChevronDown className={cn("h-3 w-3 opacity-75 transition-transform", isOpen && "rotate-180")} />
                  </button>

                  <AnimatePresence>
                    {isOpen && (
                      <motion.div
                        role="menu"
                        initial={{ opacity: 0, y: 4 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 4 }}
                        transition={{ duration: 0.12 }}
                        className="absolute left-0 top-full w-[290px] border border-[#DDD9CE] border-t-2 border-t-[#C7AD80] bg-white text-[#101C2B] shadow-xl py-1.5 z-50"
                      >
                        {group.items.map((item) => (
                          <NavLink
                            key={item.to}
                            role="menuitem"
                            to={item.to}
                            onClick={() => setOpenMenu(null)}
                            className="block px-4 py-2.5 hover:bg-[#F4F3EF] transition-colors border-b border-[#F4F3EF] last:border-b-0"
                          >
                            <div className="text-[12.5px] font-semibold text-[#101C2B]">{item.label}</div>
                            <div className="text-[11px] text-[#5C6B7C] mt-0.5 leading-snug">{item.description}</div>
                          </NavLink>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              );
            })}
          </nav>

          {/* Header Controls */}
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setPresentationOpen(true)}
              className="hidden sm:inline-flex items-center gap-1.5 border border-[#C7AD80]/60 bg-[#17273B] px-2.5 py-1.5 text-[11.5px] font-medium text-[#DFD0B4] hover:bg-[#C7AD80] hover:text-[#101C2B] transition-colors"
            >
              <Presentation className="h-3.5 w-3.5" />
              <span className="hidden xl:inline">Present</span>
            </button>

            <button
              type="button"
              onClick={() => setCommandPaletteOpen(true)}
              aria-label="Open command palette"
              className="inline-flex items-center gap-2 border border-white/15 bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] text-[#CBD5E1] hover:border-[#C7AD80]/70 hover:text-white transition-colors"
            >
              <Search className="h-3.5 w-3.5" />
              <kbd className="hidden xl:inline font-mono text-[10px] text-[#B6C4D4]">⌘K</kbd>
            </button>

            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden p-1.5 text-[#CBD5E1] hover:text-white border border-white/15"
            >
              <Menu className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Contextual Analytical Scope Sub-bar */}
      <div className="border-b border-[#DDD9CE] bg-[#FFFFFF] overflow-x-hidden">
        <div className="mx-auto max-w-[1440px] px-3 sm:px-6 lg:px-5 xl:px-8 py-2 flex flex-wrap items-center justify-between gap-2 text-[12px] min-w-0">
          <div className="flex items-center gap-2 min-w-0 max-w-full">
            <span className="eyebrow text-[#687789] hidden sm:inline">{meta.section}</span>
            <span className="text-[#C7AD80] hidden sm:inline">/</span>
            <h1 className="text-[13.5px] font-semibold text-[#101C2B] truncate">{meta.title}</h1>
            {meta.fixedScope && (
              <Badge tone="neutral">
                <Lock className="h-2.5 w-2.5" /> Fixed Scope
              </Badge>
            )}
          </div>

          {meta.showScopeControls ? (
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1.5 w-full sm:w-auto max-w-full min-w-0">
              <div className="flex flex-wrap items-center gap-1 min-w-0 max-w-full">
                <span className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#5C6B7C] shrink-0 mr-0.5">Scope</span>
                <input
                  type="date"
                  aria-label="Start date"
                  value={filters.startDate}
                  min={minDate}
                  max={filters.endDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-[106px] sm:w-auto min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1 py-0.5 text-[10.5px] sm:text-[11px] tabular-nums text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                />
                <span className="text-[#687789]">–</span>
                <input
                  type="date"
                  aria-label="End date"
                  value={filters.endDate}
                  min={filters.startDate}
                  max={maxDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-[106px] sm:w-auto min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1 py-0.5 text-[10.5px] sm:text-[11px] tabular-nums text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                />
              </div>

              <div className="flex items-center gap-1 min-w-0 max-w-full">
                <span className="text-[10px] sm:text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#5C6B7C] shrink-0">Market</span>
                <select
                  aria-label="Filter by city"
                  value={filters.cities.length === 1 ? filters.cities[0] : ""}
                  onChange={(e) => setCities(e.target.value ? [e.target.value] : [])}
                  className="max-w-[116px] sm:max-w-[130px] min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1.5 py-0.5 text-[10.5px] sm:text-[11px] text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                >
                  <option value="">All 4 Markets</option>
                  {cityOptions.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-1 min-w-0 max-w-full">
                <span className="text-[10px] sm:text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#5C6B7C] shrink-0">Week</span>
                <select
                  aria-label="Filter by week"
                  value={filters.weekNumber !== null ? String(filters.weekNumber) : ""}
                  onChange={(e) => {
                    const v = e.target.value;
                    if (!v) {
                      setWeek(null);
                      return;
                    }
                    const found = (filterOpts.data?.weeks ?? []).find((w) => String(w.week_number) === v) ?? null;
                    setWeek(found);
                  }}
                  className="max-w-[138px] sm:max-w-[155px] min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1.5 py-0.5 text-[10.5px] sm:text-[11px] text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                >
                  <option value="">All Post (Wk 9–16)</option>
                  {(filterOpts.data?.weeks ?? []).map((w) => (
                    <option key={w.week_number} value={String(w.week_number)}>{w.label}</option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-1 min-w-0 max-w-full">
                <span className="text-[10px] sm:text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#5C6B7C] shrink-0">Arm</span>
                <select
                  aria-label="Filter by experiment group"
                  value={filters.experimentGroup}
                  onChange={(e) => setExperimentGroup(e.target.value as ExperimentGroup)}
                  className="max-w-[132px] sm:max-w-[148px] min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1.5 py-0.5 text-[10.5px] sm:text-[11px] text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                >
                  <option value="all">All Arms</option>
                  <option value="control">Control (₹25 fee)</option>
                  <option value="free_delivery">Free Delivery (₹0)</option>
                </select>
              </div>

              <div className="flex items-center gap-1 min-w-0 max-w-full">
                <span className="text-[10px] sm:text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#5C6B7C] shrink-0">Basis</span>
                <select
                  aria-label="Refund scenario"
                  value={filters.scenario}
                  onChange={(e) => setScenario(e.target.value as RefundScenario)}
                  className="max-w-[175px] sm:max-w-[190px] min-w-0 border border-[#DDD9CE] bg-[#F4F3EF] px-1.5 py-0.5 text-[10.5px] sm:text-[11px] text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                >
                  <option value="A">Scenario A · Official (0%)</option>
                  <option value="B">Scenario B · Sensitivity (22%)</option>
                  <option value="C">Scenario C · Stress (100%)</option>
                </select>
              </div>

              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={resetFilters}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#825D1F] hover:text-[#101C2B] transition-colors"
                >
                  <RotateCcw className="h-3 w-3" /> Reset
                </button>
              )}
            </div>
          ) : (
            <div className="text-[11px] text-[#5C6B7C] tabular-nums">
              {healthQuery.data?.data_mode === "aggregate_snapshot"
                ? "Aggregate Snapshot Mode · 03 Aug – 22 Nov 2026 IST · No Raw/Customer Rows"
                : "Historical Snapshot · 03 Aug – 22 Nov 2026 IST · Read-Only Warehouse"}
            </div>
          )}
        </div>
        {healthQuery.data?.data_mode === "aggregate_snapshot" && (
          <div className="border-t border-[#E8D9B5] bg-[#FDF9EE] px-4 py-1.5 text-[10.5px] text-[#6B4E16] lg:px-7">
            <div className="mx-auto max-w-[1440px]">
              <strong>Aggregate-snapshot mode active:</strong>{" "}
              Serving privacy-safe pre-aggregated metrics only (every cell &ge; 10; no raw CSVs, customer IDs, order rows, or <code>nightowl.duckdb</code> hosted).
              Arbitrary custom-window repeat rates and single-arm store-night heatmaps are marked unavailable (—) rather than approximated.
            </div>
          </div>
        )}
        {meta.showScopeControls && filters.experimentGroup !== "all" && (
          <div className="border-t border-[#E8D9B5] bg-[#FDF9EE] px-4 py-1.5 text-[10.5px] text-[#6B4E16] lg:px-7">
            <div className="mx-auto max-w-[1440px]">
              <strong>Single-arm view ({filters.experimentGroup === "control" ? "Control" : "Free Delivery"}):</strong>{" "}
              Store-nights are shared across both arms. Fixed night store costs use order-level pro-rata allocation (sums to ₹20,60,800 across both arms).
              Store-night density, break-even density, and profitable-night % are marked unavailable (—) because they are not attributable to a single randomized arm.
            </div>
          </div>
        )}
      </div>

      {/* Mobile Navigation Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 bg-[#101C2B]/45 lg:hidden"
              onClick={() => setMobileOpen(false)}
            />
            <motion.aside
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "tween", duration: 0.2 }}
              className="fixed inset-y-0 right-0 z-50 w-[290px] max-w-[86vw] bg-[#101C2B] text-white flex flex-col border-l border-[#C7AD80]/40 lg:hidden shadow-2xl"
            >
              <div className="flex items-center justify-between px-5 h-14 border-b border-white/10">
                <span className="text-[11.5px] font-semibold tracking-[0.12em] uppercase text-[#DFD0B4]">
                  Navigation
                </span>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="p-1 text-[#CBD5E1] hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto px-5 py-4 space-y-5">
                {NAV_GROUPS.map((g) => (
                  <div key={g.id}>
                    <div className="eyebrow text-[#C7AD80] mb-2">{g.label}</div>
                    <div className="space-y-1 border-l border-white/15 pl-3">
                      {g.items.map((item) => (
                        <NavLink
                          key={item.to}
                          to={item.to}
                          onClick={() => setMobileOpen(false)}
                          className="block py-1.5 text-[13px] text-[#E2E8F0] hover:text-[#DFD0B4]"
                        >
                          {item.label}
                        </NavLink>
                      ))}
                    </div>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    setPresentationOpen(true);
                  }}
                  className="w-full flex items-center justify-center gap-2 border border-[#C7AD80]/70 py-2 text-[12.5px] font-medium text-[#DFD0B4]"
                >
                  <Presentation className="h-4 w-4" /> Launch Presentation Mode
                </button>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Workspace */}
      <main className="flex-1 mx-auto max-w-[1440px] w-full min-w-0 px-4 sm:px-6 lg:px-8 py-6">
        {children}
      </main>

      {/* Restrained Institutional Footer */}
      <footer className="border-t border-[#DDD9CE] bg-white/60 mt-8">
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#5C6B7C]">
          <span>
            <strong className="text-[#101C2B] font-semibold tracking-[0.04em]">NIGHTOWL INTELLIGENCE</strong> · Clarity in complexity. Precision in decisions.
          </span>
          <span className="tabular-nums">
            Zippto Night Owl · AccioJob India AI Open Round 2 · Read-only DuckDB warehouse
          </span>
        </div>
      </footer>

      <EvidenceDrawer />
      <CommandPalette />
      <PresentationMode />

      <AnimatePresence>
        {toast && (
          <motion.div
            key={toast.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 10 }}
            className={cn(
              "fixed bottom-5 right-5 z-[70] border px-4 py-2.5 text-[12px] font-medium shadow-lg",
              toast.tone === "success" && "border-[#C7AD80]/60 bg-[#101C2B] text-white",
              toast.tone === "info" && "border-[#DDD9CE] bg-white text-[#101C2B]",
              toast.tone === "warning" && "border-[#E4D2B0] bg-[#F8F2E6] text-[#73521A]"
            )}
          >
            {toast.message}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
