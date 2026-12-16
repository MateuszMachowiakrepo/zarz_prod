export type Status = "ok" | "warning" | "exceeded" | "unplanned";

export type User = { id: number; email: string; display_name: string };
export type Category = { id: number; name: string };

export type Budget = {
  month: string;
  income: number;
  allocated_percent: number;
  allocations: { category_id: number; name: string; percent: number }[];
};

export type Expense = {
  id: number;
  category_id: number;
  category_name: string;
  amount: number;
  spent_on: string;
  description: string;
};
export type ExpensePage = { items: Expense[]; total: number; page: number; per_page: number };

export type CategorySummary = {
  category_id: number;
  name: string;
  limit: number | null;
  spent: number;
  status: Status;
  usage_percent: number | null;
};
export type DailyTotal = { date: string; spent: number; cumulative: number };
export type Summary = {
  from: string;
  to: string;
  income: number | null;
  spent: number;
  remaining: number | null;
  status: Status;
  categories: CategorySummary[];
  daily: DailyTotal[];
};

export type Forecast = {
  month: string;
  days_left: number;
  income: number | null;
  spent: number;
  forecast: number;
  categories: {
    category_id: number;
    name: string;
    limit: number | null;
    spent: number;
    forecast: number;
  }[];
};

export type Tip = { title: string; body: string };
export type Alert = {
  category_id: number | null;
  name: string;
  severity: "exceeded" | "at_risk";
  limit: number;
  spent: number;
  forecast: number;
  over: number;
  action: string;
  tips: Tip[];
};
export type Tips = { month: string; alerts: Alert[]; general: Tip[] };

export type ChatMessage = { id: number; role: "user" | "assistant"; content: string };
