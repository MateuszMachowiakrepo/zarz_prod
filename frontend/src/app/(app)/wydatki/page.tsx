import type { Metadata } from "next";
import { Expenses } from "@/components/expenses";

export const metadata: Metadata = { title: "Wydatki" };

export default function Page() {
  return <Expenses />;
}
