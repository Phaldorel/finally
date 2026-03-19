"use client";

import type { PortfolioData, ConnectionStatus } from "@/types";

interface HeaderProps {
  portfolio: PortfolioData | null;
  connectionStatus: ConnectionStatus;
}

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(value);
}

const statusColors: Record<ConnectionStatus, string> = {
  connected: "bg-green",
  connecting: "bg-accent-yellow",
  disconnected: "bg-red",
};

export default function Header({ portfolio, connectionStatus }: HeaderProps) {
  const totalValue = portfolio?.total_value ?? 10000;
  const cashBalance = portfolio?.cash_balance ?? 10000;

  return (
    <header className="flex items-center justify-between px-4 py-2 bg-bg-card border-b border-border-muted h-12 shrink-0">
      <div className="flex items-center gap-3">
        <h1 className="text-lg font-bold text-accent-yellow tracking-wide">
          FinAlly
        </h1>
        <span className="text-xs text-text-secondary">Finance Ally</span>
        <div className="flex items-center gap-1.5 ml-2">
          <div
            className={`w-2 h-2 rounded-full ${statusColors[connectionStatus]}`}
          />
          <span className="text-[10px] text-text-secondary uppercase">
            {connectionStatus}
          </span>
        </div>
      </div>
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-[10px] text-text-secondary uppercase">
              Portfolio
            </div>
            <div className="text-sm font-semibold text-text-primary">
              {formatCurrency(totalValue)}
            </div>
          </div>
          <div className="text-right">
            <div className="text-[10px] text-text-secondary uppercase">
              Cash
            </div>
            <div className="text-sm font-semibold text-text-primary">
              {formatCurrency(cashBalance)}
            </div>
          </div>
        </div>
        <span className="px-2 py-0.5 text-[10px] font-bold uppercase bg-accent-yellow/20 text-accent-yellow border border-accent-yellow/40 rounded">
          Simulated Data
        </span>
      </div>
    </header>
  );
}
