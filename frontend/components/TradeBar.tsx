"use client";

import { useState, useCallback } from "react";

interface TradeBarProps {
  selectedTicker: string | null;
}

export default function TradeBar({ selectedTicker }: TradeBarProps) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<{
    message: string;
    type: "success" | "error";
  } | null>(null);

  const activeTicker = ticker || selectedTicker || "";

  const executeTrade = useCallback(
    async (side: "buy" | "sell") => {
      const t = activeTicker.trim().toUpperCase();
      const q = parseFloat(quantity);
      if (!t || !q || q <= 0) return;

      setLoading(true);
      setToast(null);

      try {
        const res = await fetch("/api/portfolio/trade", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker: t, quantity: q, side }),
        });

        if (res.ok) {
          setToast({
            message: `${side === "buy" ? "Bought" : "Sold"} ${q} ${t}`,
            type: "success",
          });
          setQuantity("");
        } else {
          const err = await res.json().catch(() => ({ detail: "Trade failed" }));
          setToast({
            message: err.detail || "Trade failed",
            type: "error",
          });
        }
      } catch {
        setToast({ message: "Network error", type: "error" });
      } finally {
        setLoading(false);
        setTimeout(() => setToast(null), 3000);
      }
    },
    [activeTicker, quantity]
  );

  return (
    <div className="bg-bg-panel rounded border border-border-muted p-3">
      <div className="flex items-center gap-2">
        <input
          type="text"
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder={selectedTicker || "Ticker"}
          className="w-20 px-2 py-1.5 text-xs bg-bg-primary border border-border-muted rounded text-text-primary placeholder:text-text-secondary/50 focus:outline-none focus:border-blue-primary uppercase"
        />
        <input
          type="number"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          placeholder="Qty"
          min="0"
          step="1"
          className="w-20 px-2 py-1.5 text-xs bg-bg-primary border border-border-muted rounded text-text-primary placeholder:text-text-secondary/50 focus:outline-none focus:border-blue-primary"
        />
        <button
          onClick={() => executeTrade("buy")}
          disabled={loading}
          className="px-4 py-1.5 text-xs font-semibold bg-purple-secondary text-white rounded hover:bg-purple-secondary/80 disabled:opacity-50 transition-colors"
        >
          BUY
        </button>
        <button
          onClick={() => executeTrade("sell")}
          disabled={loading}
          className="px-4 py-1.5 text-xs font-semibold bg-red text-white rounded hover:bg-red/80 disabled:opacity-50 transition-colors"
        >
          SELL
        </button>
        {toast && (
          <span
            className={`text-xs ml-2 ${
              toast.type === "success" ? "text-green" : "text-red"
            }`}
          >
            {toast.message}
          </span>
        )}
      </div>
    </div>
  );
}
