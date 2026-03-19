"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { PriceData, PriceHistory, WatchlistItem } from "@/types";
import { createChart, ColorType, LineSeries, type IChartApi } from "lightweight-charts";

interface WatchlistProps {
  prices: Map<string, PriceData>;
  priceHistory: Map<string, PriceHistory[]>;
  selectedTicker: string | null;
  onSelectTicker: (ticker: string) => void;
}

function Sparkline({ data }: { data: PriceHistory[] }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      width: 80,
      height: 32,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "transparent",
      },
      grid: {
        vertLines: { visible: false },
        horzLines: { visible: false },
      },
      rightPriceScale: { visible: false },
      timeScale: { visible: false },
      handleScroll: false,
      handleScale: false,
      crosshair: {
        vertLine: { visible: false },
        horzLine: { visible: false },
      },
    });

    const series = chart.addSeries(LineSeries, {
      color: "#209dd7",
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    });

    chartRef.current = chart;

    if (data.length > 1) {
      series.setData(
        data.map((d) => ({ time: d.time as number, value: d.value }))
      );
      chart.timeScale().fitContent();
    }

    return () => {
      chart.remove();
      chartRef.current = null;
    };
  }, [data]);

  return <div ref={containerRef} className="w-20 h-8" />;
}

export default function Watchlist({
  prices,
  priceHistory,
  selectedTicker,
  onSelectTicker,
}: WatchlistProps) {
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [newTicker, setNewTicker] = useState("");
  const [flashStates, setFlashStates] = useState<Map<string, string>>(
    new Map()
  );
  const prevPricesRef = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    fetch("/api/watchlist")
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data)) setWatchlist(data);
      })
      .catch(() => {});
  }, []);

  // Track price flashes
  useEffect(() => {
    const newFlashes = new Map<string, string>();
    prices.forEach((data, ticker) => {
      const prev = prevPricesRef.current.get(ticker);
      if (prev !== undefined && prev !== data.price) {
        newFlashes.set(ticker, data.price > prev ? "flash-up" : "flash-down");
      }
      prevPricesRef.current.set(ticker, data.price);
    });

    if (newFlashes.size > 0) {
      setFlashStates(newFlashes);
      const timer = setTimeout(() => setFlashStates(new Map()), 500);
      return () => clearTimeout(timer);
    }
  }, [prices]);

  const addTicker = useCallback(async () => {
    const ticker = newTicker.trim().toUpperCase();
    if (!ticker) return;
    try {
      const res = await fetch("/api/watchlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker }),
      });
      if (res.ok) {
        const item = await res.json();
        setWatchlist((prev) => [...prev, item]);
        setNewTicker("");
      }
    } catch {
      // ignore
    }
  }, [newTicker]);

  const removeTicker = useCallback(
    async (ticker: string, e: React.MouseEvent) => {
      e.stopPropagation();
      try {
        const res = await fetch(`/api/watchlist/${ticker}`, {
          method: "DELETE",
        });
        if (res.ok) {
          setWatchlist((prev) => prev.filter((w) => w.ticker !== ticker));
        }
      } catch {
        // ignore
      }
    },
    []
  );

  return (
    <div className="flex flex-col h-full bg-bg-panel border-r border-border-muted">
      <div className="px-3 py-2 border-b border-border-muted">
        <h2 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
          Watchlist
        </h2>
      </div>
      <div className="flex-1 overflow-y-auto">
        {watchlist.map((item) => {
          const priceData = prices.get(item.ticker);
          const history = priceHistory.get(item.ticker) || [];
          const price = priceData?.price ?? 0;
          const prevPrice = priceData?.prev_price ?? price;
          const change = prevPrice ? ((price - prevPrice) / prevPrice) * 100 : 0;
          const flash = flashStates.get(item.ticker) || "";
          const isSelected = selectedTicker === item.ticker;

          return (
            <div
              key={item.ticker}
              onClick={() => onSelectTicker(item.ticker)}
              className={`flex items-center justify-between px-3 py-1.5 cursor-pointer border-b border-border-muted/50 hover:bg-bg-card/50 transition-colors ${
                isSelected ? "bg-bg-card border-l-2 border-l-blue-primary" : ""
              } ${flash}`}
            >
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-text-primary">
                  {item.ticker}
                </div>
                <div className="text-[10px] text-text-secondary">
                  {price > 0 ? `$${price.toFixed(2)}` : "--"}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Sparkline data={history} />
                <div className="text-right w-14">
                  <span
                    className={`text-[10px] font-medium ${
                      change >= 0 ? "text-green" : "text-red"
                    }`}
                  >
                    {change >= 0 ? "+" : ""}
                    {change.toFixed(2)}%
                  </span>
                </div>
                <button
                  onClick={(e) => removeTicker(item.ticker, e)}
                  className="text-text-secondary hover:text-red text-xs ml-1 opacity-0 group-hover:opacity-100"
                  title="Remove"
                >
                  x
                </button>
              </div>
            </div>
          );
        })}
      </div>
      <div className="p-2 border-t border-border-muted">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addTicker();
          }}
          className="flex gap-1"
        >
          <input
            type="text"
            value={newTicker}
            onChange={(e) => setNewTicker(e.target.value)}
            placeholder="Add ticker..."
            className="flex-1 px-2 py-1 text-xs bg-bg-primary border border-border-muted rounded text-text-primary placeholder:text-text-secondary/50 focus:outline-none focus:border-blue-primary"
          />
          <button
            type="submit"
            className="px-2 py-1 text-xs bg-blue-primary text-white rounded hover:bg-blue-primary/80"
          >
            +
          </button>
        </form>
      </div>
    </div>
  );
}
