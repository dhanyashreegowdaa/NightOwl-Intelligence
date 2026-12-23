import { ReactNode } from "react";
import { AlertCircle, Info } from "lucide-react";
import { cn } from "../services/format";

export function Sheet({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("border border-[#DDD9CE] bg-white p-5 min-w-0 max-w-full", className)}>
      {children}
    </div>
  );
}

/* Alias preserved for clean imports across views */
export const Card = Sheet;

export function Badge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "positive" | "negative" | "warning" | "brand" | "champagne";
}) {
  const map = {
    neutral: "bg-[#F4F3EF] text-[#26384A] border-[#DDD9CE]",
    positive: "bg-[#EAF3EF] text-[#1A5844] border-[#BFD8CE]",
    negative: "bg-[#F9EDED] text-[#8F2E2E] border-[#E7C6C6]",
    warning: "bg-[#F8F2E6] text-[#73521A] border-[#E4D2B0]",
    brand: "bg-[#101C2B] text-[#F4F3EF] border-[#101C2B]",
    champagne: "bg-[#17273B] text-[#DFD0B4] border-[#C7AD80]/50",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-[2px] border px-2 py-0.5 text-[10.5px] font-semibold tracking-[0.04em] uppercase whitespace-nowrap",
        map[tone]
      )}
    >
      {children}
    </span>
  );
}

export function MetricStripItem({
  label,
  value,
  subtext,
  tone = "neutral",
  onEvidence,
  dark = false,
}: {
  label: string;
  value: string;
  subtext?: string;
  tone?: "neutral" | "positive" | "negative" | "warning";
  onEvidence?: () => void;
  dark?: boolean;
}) {
  const valColor = dark
    ? {
        neutral: "text-white",
        positive: "text-[#7ED0B0]",
        negative: "text-[#EE9B9B]",
        warning: "text-[#E6CC99]",
      }[tone]
    : {
        neutral: "text-[#101C2B]",
        positive: "text-[#216B53]",
        negative: "text-[#B34040]",
        warning: "text-[#825D1F]",
      }[tone];

  return (
    <div className="min-w-0">
      <div className="flex items-center justify-between gap-2">
        <span
          className={cn(
            "text-[10.5px] font-semibold uppercase tracking-[0.09em]",
            dark ? "text-[#C7AD80]" : "text-[#5C6B7C]"
          )}
        >
          {label}
        </span>
        {onEvidence && (
          <button
            type="button"
            onClick={onEvidence}
            title={`Evidence traceability for ${label}`}
            aria-label={`View evidence for ${label}`}
            className={cn(
              "p-0.5 transition-colors shrink-0",
              dark
                ? "text-[#9EB0C4] hover:text-[#DFD0B4]"
                : "text-[#687789] hover:text-[#101C2B]"
            )}
          >
            <Info className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
      <div className={cn("mt-1.5 text-[22px] sm:text-[24px] leading-tight font-semibold tracking-tight tabular-nums", valColor)}>
        {value}
      </div>
      {subtext && (
        <div
          className={cn(
            "mt-1 text-[11.5px] leading-snug",
            dark ? "text-[#B6C4D4]" : "text-[#5C6B7C]"
          )}
        >
          {subtext}
        </div>
      )}
    </div>
  );
}

/* Kept for clean compatibility with secondary metric blocks */
export function KpiCard({
  label,
  value,
  subtext,
  tone = "neutral",
  badge,
  onEvidence,
}: {
  label: string;
  value: string;
  subtext?: string;
  tone?: "neutral" | "positive" | "negative" | "warning";
  badge?: ReactNode;
  onEvidence?: () => void;
}) {
  const valColor = {
    neutral: "text-[#101C2B]",
    positive: "text-[#216B53]",
    negative: "text-[#B34040]",
    warning: "text-[#825D1F]",
  }[tone];

  return (
    <div className="border-t-2 border-[#101C2B] bg-white border-x border-b border-x-[#DDD9CE] border-b-[#DDD9CE] px-4 py-3.5 flex flex-col justify-between">
      <div className="flex items-start justify-between gap-2">
        <span className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-[#5C6B7C]">{label}</span>
        <div className="flex items-center gap-1.5 shrink-0">
          {badge}
          {onEvidence && (
            <button
              type="button"
              onClick={onEvidence}
              title={`Evidence traceability for ${label}`}
              aria-label={`View evidence for ${label}`}
              className="p-0.5 text-[#687789] hover:text-[#101C2B] transition-colors"
            >
              <Info className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>
      <div className={cn("mt-2 text-[22px] leading-tight font-semibold tracking-tight tabular-nums", valColor)}>
        {value}
      </div>
      {subtext && <div className="mt-1 text-[11.5px] text-[#5C6B7C] leading-snug">{subtext}</div>}
    </div>
  );
}

export function SectionHeader({
  eyebrow,
  title,
  subtitle,
  action,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-3.5 flex flex-wrap items-end justify-between gap-3 border-b border-[#E9E6DE] pb-2.5">
      <div>
        {eyebrow && <div className="eyebrow text-[#825D1F] mb-1">{eyebrow}</div>}
        <h2 className="text-[14.5px] font-semibold text-[#101C2B] tracking-tight">{title}</h2>
        {subtitle && <p className="text-[12px] text-[#5C6B7C] mt-0.5">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function PageLoading({ rows = 2 }: { rows?: number }) {
  return (
    <div className="space-y-5 animate-pulse">
      <div className="h-44 bg-[#101C2B]/15 border border-[#DDD9CE]" />
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-64 border border-[#DDD9CE] bg-white" />
      ))}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Sheet className="flex flex-col items-center justify-center py-12 text-center">
      <AlertCircle className="h-6 w-6 text-[#946C29] mb-2" />
      <h3 className="text-[14px] font-semibold text-[#101C2B]">{title}</h3>
      <p className="mt-1 max-w-md text-[12.5px] text-[#5C6B7C]">{description}</p>
    </Sheet>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <Sheet className="border-[#E7C6C6] bg-[#F9EDED] py-6">
      <div className="flex items-start gap-2.5 text-[#8F2E2E]">
        <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
        <div>
          <h3 className="text-[13.5px] font-semibold">Unable to retrieve validated analytics</h3>
          <p className="mt-0.5 text-[12.5px]">{message}</p>
        </div>
      </div>
    </Sheet>
  );
}
