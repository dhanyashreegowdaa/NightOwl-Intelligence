import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import type { ExperimentGroup, GlobalFilters, MetricEvidence, RefundScenario, WeekOption } from "../types/api";

export const DEFAULT_FILTERS: GlobalFilters = {
  startDate: "2026-09-28",
  endDate: "2026-11-22",
  weekNumber: null,
  cities: [],
  stores: [],
  scenario: "A",
  experimentGroup: "all",
};

export interface ToastItem {
  id: number;
  message: string;
  tone: "success" | "info" | "warning";
}

interface AppContextValue {
  filters: GlobalFilters;
  setStartDate: (d: string) => void;
  setEndDate: (d: string) => void;
  setWeek: (week: WeekOption | null) => void;
  setCities: (cities: string[]) => void;
  toggleCity: (city: string) => void;
  setStores: (stores: string[]) => void;
  setScenario: (scenario: RefundScenario) => void;
  setExperimentGroup: (group: ExperimentGroup) => void;
  resetFilters: () => void;
  hasActiveFilters: boolean;

  evidenceMetricId: string | null;
  evidenceMetric: MetricEvidence | null;
  openEvidence: (metricId: string) => void;
  closeEvidence: () => void;
  metricsCatalog: MetricEvidence[];

  commandPaletteOpen: boolean;
  setCommandPaletteOpen: (open: boolean) => void;

  presentationOpen: boolean;
  setPresentationOpen: (open: boolean) => void;

  pendingPreset: string | null;
  setPendingPreset: (preset: string | null) => void;

  toast: ToastItem | null;
  showToast: (message: string, tone?: ToastItem["tone"]) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [filters, setFilters] = useState<GlobalFilters>(DEFAULT_FILTERS);
  const [evidenceMetricId, setEvidenceMetricId] = useState<string | null>(null);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [presentationOpen, setPresentationOpen] = useState(false);
  const [pendingPreset, setPendingPreset] = useState<string | null>(null);
  const [toast, setToast] = useState<ToastItem | null>(null);

  const metricsQuery = useQuery({
    queryKey: ["metrics"],
    queryFn: api.metrics,
    staleTime: 60 * 60 * 1000,
  });

  const metricsCatalog = useMemo(() => metricsQuery.data?.metrics ?? [], [metricsQuery.data]);

  const evidenceMetric = useMemo(() => {
    if (!evidenceMetricId) return null;
    return metricsCatalog.find((m) => m.id === evidenceMetricId) ?? null;
  }, [evidenceMetricId, metricsCatalog]);

  const showToast = useCallback((message: string, tone: ToastItem["tone"] = "success") => {
    const id = Date.now();
    setToast({ id, message, tone });
    window.setTimeout(() => {
      setToast((curr) => (curr && curr.id === id ? null : curr));
    }, 3200);
  }, []);

  const setStartDate = useCallback((startDate: string) => {
    setFilters((prev) => ({
      ...prev,
      weekNumber: null,
      startDate,
      endDate: startDate > prev.endDate ? startDate : prev.endDate,
    }));
  }, []);

  const setEndDate = useCallback((endDate: string) => {
    setFilters((prev) => ({
      ...prev,
      weekNumber: null,
      endDate,
      startDate: endDate < prev.startDate ? endDate : prev.startDate,
    }));
  }, []);

  const setWeek = useCallback((week: WeekOption | null) => {
    setFilters((prev) =>
      week
        ? { ...prev, weekNumber: week.week_number, startDate: week.start_date, endDate: week.end_date }
        : { ...prev, weekNumber: null, startDate: DEFAULT_FILTERS.startDate, endDate: DEFAULT_FILTERS.endDate }
    );
  }, []);

  const setCities = useCallback((cities: string[]) => {
    setFilters((prev) => ({ ...prev, cities, stores: [] }));
  }, []);

  const toggleCity = useCallback((city: string) => {
    setFilters((prev) => {
      const exists = prev.cities.includes(city);
      const next = exists ? prev.cities.filter((c) => c !== city) : [...prev.cities, city];
      return { ...prev, cities: next, stores: [] };
    });
  }, []);

  const setStores = useCallback((stores: string[]) => {
    setFilters((prev) => ({ ...prev, stores }));
  }, []);

  const setScenario = useCallback((scenario: RefundScenario) => {
    setFilters((prev) => ({ ...prev, scenario }));
  }, []);

  const setExperimentGroup = useCallback((experimentGroup: ExperimentGroup) => {
    setFilters((prev) => ({ ...prev, experimentGroup }));
  }, []);

  const resetFilters = useCallback(() => {
    setFilters(DEFAULT_FILTERS);
    showToast("Analytical scope restored to post-launch baseline", "info");
  }, [showToast]);

  const hasActiveFilters =
    filters.startDate !== DEFAULT_FILTERS.startDate ||
    filters.endDate !== DEFAULT_FILTERS.endDate ||
    filters.weekNumber !== null ||
    filters.cities.length > 0 ||
    filters.stores.length > 0 ||
    filters.scenario !== DEFAULT_FILTERS.scenario ||
    filters.experimentGroup !== DEFAULT_FILTERS.experimentGroup;

  const openEvidence = useCallback((metricId: string) => {
    setEvidenceMetricId(metricId);
  }, []);

  const closeEvidence = useCallback(() => {
    setEvidenceMetricId(null);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandPaletteOpen((open) => !open);
      } else if (e.key === "Escape") {
        if (commandPaletteOpen) setCommandPaletteOpen(false);
        else if (evidenceMetricId) setEvidenceMetricId(null);
        else if (presentationOpen) setPresentationOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandPaletteOpen, evidenceMetricId, presentationOpen]);

  const value = useMemo<AppContextValue>(
    () => ({
      filters,
      setStartDate,
      setEndDate,
      setWeek,
      setCities,
      toggleCity,
      setStores,
      setScenario,
      setExperimentGroup,
      resetFilters,
      hasActiveFilters,
      evidenceMetricId,
      evidenceMetric,
      openEvidence,
      closeEvidence,
      metricsCatalog,
      commandPaletteOpen,
      setCommandPaletteOpen,
      presentationOpen,
      setPresentationOpen,
      pendingPreset,
      setPendingPreset,
      toast,
      showToast,
    }),
    [
      filters,
      setStartDate,
      setEndDate,
      setWeek,
      setCities,
      toggleCity,
      setStores,
      setScenario,
      setExperimentGroup,
      resetFilters,
      hasActiveFilters,
      evidenceMetricId,
      evidenceMetric,
      openEvidence,
      closeEvidence,
      metricsCatalog,
      commandPaletteOpen,
      presentationOpen,
      pendingPreset,
      toast,
      showToast,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
