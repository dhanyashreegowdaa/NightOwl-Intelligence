function groupIndianInt(n: number): string {
  const s = Math.abs(Math.trunc(n)).toString();
  if (s.length <= 3) return s;
  const last3 = s.slice(-3);
  let rest = s.slice(0, -3);
  const parts: string[] = [];
  while (rest.length > 2) {
    parts.unshift(rest.slice(-2));
    rest = rest.slice(0, -2);
  }
  if (rest) parts.unshift(rest);
  return `${parts.join(",")},${last3}`;
}

export function formatInr(value: number | null | undefined, decimals = 2, showSign = false): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  const sign = value < 0 ? "−" : showSign && value > 0 ? "+" : "";
  const abs = Math.abs(value);
  const fixed = abs.toFixed(decimals);
  const [whole, frac] = fixed.split(".");
  const grouped = groupIndianInt(Number(whole));
  return decimals > 0 ? `${sign}₹${grouped}.${frac}` : `${sign}₹${grouped}`;
}

export function formatInrCompact(value: number | null | undefined, showSign = false): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  const sign = value < 0 ? "−" : showSign && value > 0 ? "+" : "";
  const abs = Math.abs(value);
  if (abs >= 1e7) return `${sign}₹${(abs / 1e7).toFixed(2)} Cr`;
  if (abs >= 1e5) return `${sign}₹${(abs / 1e5).toFixed(2)} L`;
  if (abs >= 1e3) return `${sign}₹${groupIndianInt(Math.round(abs))}`;
  return `${sign}₹${abs.toFixed(2)}`;
}

export function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  return Math.round(value).toLocaleString("en-IN");
}

export function formatPct(value: number | null | undefined, decimals = 2, showSign = false): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  const sign = value < 0 ? "−" : showSign && value > 0 ? "+" : "";
  return `${sign}${Math.abs(value).toFixed(decimals)}%`;
}

export function formatDecimal(value: number | null | undefined, decimals = 2, showSign = false): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  const sign = value < 0 ? "−" : showSign && value > 0 ? "+" : "";
  return `${sign}${Math.abs(value).toFixed(decimals)}`;
}

export function cn(...classes: (string | false | null | undefined)[]): string {
  return classes.filter(Boolean).join(" ");
}
