"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { ChatMessage, ChatActions } from "@/types";

interface ChatPanelProps {
  isOpen: boolean;
  onToggle: () => void;
}

function ActionBubble({ actions }: { actions: ChatActions }) {
  return (
    <div className="space-y-1 mt-1">
      {actions.trades_executed?.map((trade, i) => (
        <div
          key={i}
          className={`text-[10px] px-2 py-1 rounded ${
            trade.success
              ? "bg-green/10 text-green border border-green/20"
              : "bg-red/10 text-red border border-red/20"
          }`}
        >
          {trade.success
            ? `${trade.side === "buy" ? "Bought" : "Sold"} ${trade.quantity} ${trade.ticker} @ $${trade.price.toFixed(2)}`
            : `Failed: ${trade.error}`}
        </div>
      ))}
      {actions.watchlist_changes?.map((change, i) => (
        <div
          key={`w${i}`}
          className={`text-[10px] px-2 py-1 rounded ${
            change.success
              ? "bg-blue-primary/10 text-blue-primary border border-blue-primary/20"
              : "bg-red/10 text-red border border-red/20"
          }`}
        >
          {change.success
            ? `${change.action === "add" ? "Added" : "Removed"} ${change.ticker} ${change.action === "add" ? "to" : "from"} watchlist`
            : `Failed: ${change.error}`}
        </div>
      ))}
    </div>
  );
}

export default function ChatPanel({ isOpen, onToggle }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const sendMessage = useCallback(async () => {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      const data = await res.json();

      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.message || "Sorry, I could not process that request.",
        actions: data.actions || null,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: "Connection error. Please try again.",
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  }, [input, loading]);

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="fixed right-4 bottom-4 w-10 h-10 bg-purple-secondary text-white rounded-full flex items-center justify-center text-lg shadow-lg hover:bg-purple-secondary/80 z-50"
        title="Open AI Chat"
      >
        AI
      </button>
    );
  }

  return (
    <div className="flex flex-col h-full bg-bg-panel border-l border-border-muted">
      <div className="flex items-center justify-between px-3 py-2 border-b border-border-muted">
        <h2 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
          AI Assistant
        </h2>
        <button
          onClick={onToggle}
          className="text-text-secondary hover:text-text-primary text-xs"
        >
          Close
        </button>
      </div>
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-xs text-text-secondary text-center mt-8">
            Ask the AI about your portfolio, request trades, or get analysis.
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`${
              msg.role === "user" ? "ml-6" : "mr-6"
            }`}
          >
            <div
              className={`px-3 py-2 rounded text-xs leading-relaxed ${
                msg.role === "user"
                  ? "bg-purple-secondary/20 text-text-primary border border-purple-secondary/30"
                  : "bg-bg-card text-text-primary border border-border-muted"
              }`}
            >
              {msg.content}
              {msg.actions && <ActionBubble actions={msg.actions} />}
            </div>
          </div>
        ))}
        {loading && (
          <div className="mr-6">
            <div className="px-3 py-2 rounded bg-bg-card border border-border-muted">
              <span className="text-xs text-text-secondary animate-pulse">
                Thinking...
              </span>
            </div>
          </div>
        )}
      </div>
      <div className="p-2 border-t border-border-muted">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex gap-1"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask the AI..."
            disabled={loading}
            className="flex-1 px-2 py-1.5 text-xs bg-bg-primary border border-border-muted rounded text-text-primary placeholder:text-text-secondary/50 focus:outline-none focus:border-purple-secondary disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-3 py-1.5 text-xs bg-purple-secondary text-white rounded hover:bg-purple-secondary/80 disabled:opacity-50 transition-colors"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
