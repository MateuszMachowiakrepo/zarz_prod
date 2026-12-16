import type { Metadata } from "next";
import { BudgetWizard } from "@/components/budget-wizard";

export const metadata: Metadata = { title: "Budżet" };

export default function Page() {
  return <BudgetWizard />;
}
