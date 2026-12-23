import { useEffect, useRef } from "react";
import * as echarts from "echarts";

interface EChartProps {
  option: echarts.EChartsCoreOption;
  height?: number;
  className?: string;
  onClick?: (params: unknown) => void;
}

export function EChart({ option, height = 300, className = "", onClick }: EChartProps) {
  const ref = useRef<HTMLDivElement | null>(null);
  const inst = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!ref.current) return;
    const chart = echarts.init(ref.current, undefined, { renderer: "svg" });
    inst.current = chart;

    const ro = new ResizeObserver(() => chart.resize());
    ro.observe(ref.current);

    return () => {
      ro.disconnect();
      chart.dispose();
      inst.current = null;
    };
  }, []);

  useEffect(() => {
    if (!inst.current) return;
    inst.current.setOption(option, { notMerge: true });
  }, [option]);

  useEffect(() => {
    if (!inst.current || !onClick) return;
    const chart = inst.current;
    chart.off("click");
    chart.on("click", onClick);
  }, [onClick]);

  return <div ref={ref} style={{ height }} className={`w-full ${className}`} />;
}
