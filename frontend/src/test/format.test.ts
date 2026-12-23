import { describe, expect, it } from "vitest";
import { formatCount, formatDecimal, formatInr, formatInrCompact, formatPct } from "../services/format";

describe("Indian currency and numeric formatters", () => {
  it("formats INR with Indian grouping and minus sign", () => {
    expect(formatInr(95121024.41, 2)).toBe("₹9,51,21,024.41");
    expect(formatInr(-631513.43, 2, true)).toBe("−₹6,31,513.43");
    expect(formatInr(0, 2)).toBe("₹0.00");
    expect(formatInr(null)).toBe("N/A");
    expect(formatInr(Number.NaN)).toBe("N/A");
  });

  it("formats compact crore and lakh values", () => {
    expect(formatInrCompact(95121024.41)).toBe("₹9.51 Cr");
    expect(formatInrCompact(-631513.43, true)).toBe("−₹6.32 L");
    expect(formatInrCompact(475.08)).toBe("₹475.08");
  });

  it("formats counts, percentages, and decimals safely", () => {
    expect(formatCount(316981)).toBe("3,16,981");
    expect(formatPct(16.8904, 2)).toBe("16.89%");
    expect(formatPct(null)).toBe("N/A");
    expect(formatDecimal(47.22, 2)).toBe("47.22");
    expect(formatDecimal(-12.48, 2, true)).toBe("−12.48");
  });
});
