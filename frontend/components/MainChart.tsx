"use client";

import { useEffect, useRef } from "react";
import type { PriceData, PriceHistory } from "@/types";
import {
  createChart,
  ColorType,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type SeriesType,
} from "lightweight-charts";

interface MainChartProps {
  ticker: string | null;
  priceData: PriceData | undefined;
  priceHistory: PriceHistory[];
}

export default function MainChart({
  ticker,
  priceData,
  priceHistory,
}: MainChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<SeriesType> | null>(null);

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
      rightPriceScale: {
        borderColor: "#30363d",
      },
      timeScale: {
        borderColor: "#30363d",
        timeVisible: true,
        secondsVisible: false,
      },
      crosshair: {
        vertLine: { color: "#8b949e", labelBackgroundColor: "#1a1a2e" },
        horzLine: { color: "#8b949e", labelBackgroundColor: "#1a1a2e" },
      },
    });

    const series = chart.addSeries(LineSeries, {
      color: "#209dd7",
      lineWidth: 2,
      priceLineColor: "#209dd7",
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
    if (!seriesRef.current || !priceHistory.length) return;
    const data = priceHistory.map((d) => ({
      time: d.time as number,
      value: d.value,
    }));
    seriesRef.current.setData(data);
    chartRef.current?.timeScale().fitContent();
  }, [ticker, priceHistory]);

  // Update last point in real-time
  useEffect(() => {
    if (!seriesRef.current || !priceData) return;
    seriesRef.current.update({
      time: (new Date(priceData.timestamp).getTime() / 1000) as number,
      value: priceData.price,
    });
  }, [priceData]);

  const price = priceData?.price;
  const prevPrice = priceData?.prev_price ?? price;
  const direction =
    price && prevPrice ? (price >= prevPrice ? "up" : "down") : "flat";

  return (
    <div className="flex flex-col h-full bg-bg-panel rounded border border-border-muted">
      <div className="flex items-center justify-between px-4 py-2 border-b border-border-muted">
        <div className="flex items-center gap-3">
          <span className="text-sm font-bold text-text-primary">
            {ticker || "Select a ticker"}
          </span>
          {price !== undefined && (
            <>
              <span
                className={`text-lg font-bold ${
                  direction === "up"
                    ? "text-green"
                    : direction === "down"
                    ? "text-red"
                    : "text-text-primary"
                }`}
              >
                ${price.toFixed(2)}
              </span>
              {prevPrice !== undefined && prevPrice > 0 && (
                <span
                  className={`text-xs ${
                    direction === "up" ? "text-green" : "text-red"
                  }`}
                >
                  {direction === "up" ? "+" : ""}
                  {((price - prevPrice) / prevPrice * 100).toFixed(2)}%
                </span>
              )}
            </>
          )}
        </div>
      </div>
      <div ref={containerRef} className="flex-1 min-h-0" />
    </div>
  );
}
