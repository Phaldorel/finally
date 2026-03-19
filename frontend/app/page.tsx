"use client";

import { useState } from "react";
import { useMarketData } from "@/hooks/useMarketData";
import Header from "@/components/Header";
import Watchlist from "@/components/Watchlist";
import MainChart from "@/components/MainChart";
import PortfolioHeatmap from "@/components/PortfolioHeatmap";
import PnLChart from "@/components/PnLChart";
import PositionsTable from "@/components/PositionsTable";
import TradeBar from "@/components/TradeBar";
import ChatPanel from "@/components/ChatPanel";

export default function Home() {
  const { prices, priceHistory, portfolio, connectionStatus } =
    useMarketData();
  const [selectedTicker, setSelectedTicker] = useState<string | null>("AAPL");
  const [chatOpen, setChatOpen] = useState(true);

  const positions = portfolio?.positions ?? [];
  const selectedPriceData = selectedTicker
    ? prices.get(selectedTicker)
    : undefined;
  const selectedHistory = selectedTicker
    ? priceHistory.get(selectedTicker) ?? []
    : [];

  return (
    <div className="flex flex-col h-screen bg-bg-primary">
      <Header portfolio={portfolio} connectionStatus={connectionStatus} />
      <div className="flex flex-1 min-h-0">
        {/* Left: Watchlist */}
        <div className="w-[280px] shrink-0">
          <Watchlist
            prices={prices}
            priceHistory={priceHistory}
            selectedTicker={selectedTicker}
            onSelectTicker={setSelectedTicker}
          />
        </div>

        {/* Center: Main content */}
        <div className="flex-1 flex flex-col min-w-0 p-2 gap-2">
          {/* Top: Main chart */}
          <div className="flex-1 min-h-0">
            <MainChart
              ticker={selectedTicker}
              priceData={selectedPriceData}
              priceHistory={selectedHistory}
            />
          </div>

          {/* Middle: Heatmap + PnL chart side by side */}
          <div className="flex gap-2 h-[180px] shrink-0">
            <div className="flex-1 min-w-0">
              <PortfolioHeatmap positions={positions} />
            </div>
            <div className="flex-1 min-w-0">
              <PnLChart portfolio={portfolio} />
            </div>
          </div>

          {/* Bottom: Positions + Trade bar */}
          <div className="flex flex-col gap-2 h-[200px] shrink-0">
            <div className="flex-1 min-h-0">
              <PositionsTable positions={positions} />
            </div>
            <TradeBar selectedTicker={selectedTicker} />
          </div>
        </div>

        {/* Right: Chat panel */}
        {chatOpen && (
          <div className="w-[320px] shrink-0">
            <ChatPanel
              isOpen={chatOpen}
              onToggle={() => setChatOpen(!chatOpen)}
            />
          </div>
        )}
      </div>
      {!chatOpen && (
        <ChatPanel isOpen={false} onToggle={() => setChatOpen(true)} />
      )}
    </div>
  );
}
