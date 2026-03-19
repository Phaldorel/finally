"use client";

import type { Position } from "@/types";

interface PositionsTableProps {
  positions: Position[];
}

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(value);
}

export default function PositionsTable({ positions }: PositionsTableProps) {
  if (positions.length === 0) {
    return (
      <div className="flex flex-col h-full bg-bg-panel rounded border border-border-muted">
        <div className="px-3 py-1.5 border-b border-border-muted">
          <h3 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
            Positions
          </h3>
        </div>
        <div className="flex items-center justify-center flex-1">
          <span className="text-xs text-text-secondary">
            No positions yet -- start trading!
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-bg-panel rounded border border-border-muted">
      <div className="px-3 py-1.5 border-b border-border-muted">
        <h3 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Positions
        </h3>
      </div>
      <div className="flex-1 overflow-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-text-secondary border-b border-border-muted">
              <th className="text-left px-3 py-1.5 font-medium">Ticker</th>
              <th className="text-right px-3 py-1.5 font-medium">Qty</th>
              <th className="text-right px-3 py-1.5 font-medium">Avg Cost</th>
              <th className="text-right px-3 py-1.5 font-medium">Price</th>
              <th className="text-right px-3 py-1.5 font-medium">P&L</th>
              <th className="text-right px-3 py-1.5 font-medium">%</th>
            </tr>
          </thead>
          <tbody>
            {positions.map((pos) => (
              <tr
                key={pos.ticker}
                className="border-b border-border-muted/50 hover:bg-bg-card/50"
              >
                <td className="px-3 py-1.5 font-semibold text-text-primary">
                  {pos.ticker}
                </td>
                <td className="px-3 py-1.5 text-right text-text-primary">
                  {pos.quantity}
                </td>
                <td className="px-3 py-1.5 text-right text-text-secondary">
                  {formatCurrency(pos.avg_cost)}
                </td>
                <td className="px-3 py-1.5 text-right text-text-primary">
                  {formatCurrency(pos.current_price)}
                </td>
                <td
                  className={`px-3 py-1.5 text-right font-medium ${
                    pos.unrealized_pnl >= 0 ? "text-green" : "text-red"
                  }`}
                >
                  {pos.unrealized_pnl >= 0 ? "+" : ""}
                  {formatCurrency(pos.unrealized_pnl)}
                </td>
                <td
                  className={`px-3 py-1.5 text-right font-medium ${
                    pos.pnl_percent >= 0 ? "text-green" : "text-red"
                  }`}
                >
                  {pos.pnl_percent >= 0 ? "+" : ""}
                  {pos.pnl_percent.toFixed(2)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
