"use client";

import { useEffect, useRef, useState } from "react";
import type { PortfolioSnapshot, PortfolioData } from "@/types";
import {
  createChart,
  ColorType,
  AreaSeries,
  type IChartApi,
  type ISeriesApi,
  type SeriesType,
} from "lightweight-charts";

interface PnLChartProps {
  portfolio: PortfolioData | null;
}

export default function PnLChart({ portfolio }: PnLChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<SeriesType> | null>(null);
  const [snapshots, setSnapshots] = useState<PortfolioSnapshot[]>([]);

  useEffect(() => {
    fetch("/api/portfolio/history?limit=500")
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data)) setSnapshots(data);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#1a1a2e" },
        textColor: "#8b949e",
      },
      grid: {
        vertLines: { color: "#30363d" },
        horzLines: { color: "#30363d" },
      },
      rightPriceScale: { borderColor: "#30363d" },
      timeScale: {
        borderColor: "#30363d",
        timeVisible: true,
        secondsVisible: false,
      },
      handleScroll: true,
      handleScale: true,
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor: "#ecad0a",
      topColor: "rgba(236, 173, 10, 0.3)",
      bottomColor: "rgba(236, 173, 10, 0.02)",
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerVisible: true,
    });

    chartRef.current = chart;
    seriesRef.current = series;

    const resizeObserver = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect;
      chart.applyOptions({ width, height });
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!seriesRef.current || snapshots.length === 0) return;
    const data = snapshots.map((s) => ({
      time: (new Date(s.recorded_at).getTime() / 1000) as number,
      value: s.total_value,
    }));
    seriesRef.current.setData(data);
    chartRef.current?.timeScale().fitContent();
  }, [snapshots]);

  // Add live point from portfolio SSE
  useEffect(() => {
    if (!seriesRef.current || !portfolio) return;
    seriesRef.current.update({
      time: (Date.now() / 1000) as number,
      value: portfolio.total_value,
    });
  }, [portfolio]);

  return (
    <div className="flex flex-col h-full bg-bg-panel rounded border border-border-muted">
      <div className="px-3 py-1.5 border-b border-border-muted">
        <h3 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Portfolio Value
        </h3>
      </div>
      <div ref={containerRef} className="flex-1 min-h-0" />
    </div>
  );
}
