"use client";

import type { Position } from "@/types";

interface PortfolioHeatmapProps {
  positions: Position[];
}

function getPnlColor(pnlPercent: number): string {
  const clamped = Math.max(-10, Math.min(10, pnlPercent));
  const ratio = (clamped + 10) / 20; // 0 = deep red, 1 = bright green
  if (ratio < 0.5) {
    const intensity = ratio / 0.5;
    const r = Math.round(248 - (248 - 100) * intensity);
    const g = Math.round(81 * intensity + 40);
    const b = Math.round(73 * intensity + 40);
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    const intensity = (ratio - 0.5) / 0.5;
    const r = Math.round(100 - 37 * intensity);
    const g = Math.round(80 + (185 - 80) * intensity);
    const b = Math.round(73 - 73 * intensity + 80 * (1 - intensity));
    return `rgb(${r}, ${g}, ${b})`;
  }
}

// Simple squarified treemap layout
function layoutTreemap(
  items: { ticker: string; weight: number; pnlPercent: number }[],
  width: number,
  height: number
): { ticker: string; x: number; y: number; w: number; h: number; pnlPercent: number }[] {
  if (items.length === 0 || width <= 0 || height <= 0) return [];

  const totalWeight = items.reduce((s, i) => s + i.weight, 0);
  if (totalWeight <= 0) return [];

  const rects: { ticker: string; x: number; y: number; w: number; h: number; pnlPercent: number }[] = [];
  let x = 0;
  let y = 0;
  let remainingW = width;
  let remainingH = height;
  let remainingWeight = totalWeight;

  const sorted = [...items].sort((a, b) => b.weight - a.weight);

  for (let i = 0; i < sorted.length; i++) {
    const item = sorted[i];
    const fraction = item.weight / remainingWeight;

    if (remainingW >= remainingH) {
      const w = remainingW * fraction;
      rects.push({
        ticker: item.ticker,
        x,
        y,
        w,
        h: remainingH,
        pnlPercent: item.pnlPercent,
      });
      x += w;
      remainingW -= w;
    } else {
      const h = remainingH * fraction;
      rects.push({
        ticker: item.ticker,
        x,
        y,
        w: remainingW,
        h,
        pnlPercent: item.pnlPercent,
      });
      y += h;
      remainingH -= h;
    }
    remainingWeight -= item.weight;
  }

  return rects;
}

export default function PortfolioHeatmap({ positions }: PortfolioHeatmapProps) {
  if (positions.length === 0) {
    return (
      <div className="flex items-center justify-center h-full bg-bg-panel rounded border border-border-muted">
        <span className="text-xs text-text-secondary">
          No positions to display
        </span>
      </div>
    );
  }

  const totalValue = positions.reduce(
    (s, p) => s + p.current_price * p.quantity,
    0
  );

  const items = positions.map((p) => ({
    ticker: p.ticker,
    weight: (p.current_price * p.quantity) / totalValue,
    pnlPercent: p.pnl_percent,
  }));

  // Use relative sizing with percentages
  const W = 100;
  const H = 100;
  const rects = layoutTreemap(items, W, H);

  return (
    <div className="flex flex-col h-full bg-bg-panel rounded border border-border-muted">
      <div className="px-3 py-1.5 border-b border-border-muted">
        <h3 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Portfolio Heatmap
        </h3>
      </div>
      <div className="flex-1 relative min-h-0 p-1">
        <div className="relative w-full h-full">
          {rects.map((rect) => (
            <div
              key={rect.ticker}
              className="absolute flex flex-col items-center justify-center overflow-hidden border border-bg-primary/30"
              style={{
                left: `${rect.x}%`,
                top: `${rect.y}%`,
                width: `${Math.max(rect.w, 0.5)}%`,
                height: `${Math.max(rect.h, 0.5)}%`,
                backgroundColor: getPnlColor(rect.pnlPercent),
              }}
            >
              <span className="text-[10px] font-bold text-white drop-shadow-sm">
                {rect.ticker}
              </span>
              <span className="text-[9px] text-white/80 drop-shadow-sm">
                {rect.pnlPercent >= 0 ? "+" : ""}
                {rect.pnlPercent.toFixed(1)}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
