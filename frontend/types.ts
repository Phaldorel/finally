export interface PriceData {
  ticker: string;
  price: number;
  prev_price: number;
  timestamp: string;
  direction: "up" | "down" | "flat";
}

export interface PriceHistory {
  time: number;
  value: number;
}

export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealized_pnl: number;
  pnl_percent: number;
}

export interface PortfolioData {
  cash_balance: number;
  total_value: number;
  positions: Position[];
}

export interface PortfolioSnapshot {
  total_value: number;
  recorded_at: string;
}

export interface WatchlistItem {
  id: string;
  ticker: string;
  added_at: string;
}

export interface TradeRequest {
  ticker: string;
  quantity: number;
  side: "buy" | "sell";
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  actions?: ChatActions | null;
  created_at: string;
}

export interface ChatActions {
  trades_executed?: TradeAction[];
  watchlist_changes?: WatchlistAction[];
}

export interface TradeAction {
  ticker: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  success: boolean;
  error: string | null;
}

export interface WatchlistAction {
  ticker: string;
  action: "add" | "remove";
  success: boolean;
  error: string | null;
}

export interface ChatResponse {
  message: string;
  trades: TradeRequest[];
  watchlist_changes: { ticker: string; action: "add" | "remove" }[];
}

export type ConnectionStatus = "connected" | "connecting" | "disconnected";
