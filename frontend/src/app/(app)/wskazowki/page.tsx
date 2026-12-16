import type { Metadata } from "next";
import { TipsView } from "@/components/tips-view";

export const metadata: Metadata = { title: "Wskazówki" };

export default function Page() {
  return <TipsView />;
}
