import type { Metadata } from "next";
import { PageTitle } from "@/components/ui";

export const metadata: Metadata = { title: "Raport" };
// Adres raportu czytamy przy każdym wejściu, a nie w trakcie budowania obrazu.
export const dynamic = "force-dynamic";

export default function ReportPage() {
  const url = process.env.POWERBI_EMBED_URL ?? "";
  return (
    <>
      <PageTitle title="Raport" />
      {url.startsWith("https://app.powerbi.com/") ? (
        <iframe
          title="Raport wydatków w Power BI"
          src={url}
          allowFullScreen
          className="h-[70vh] w-full rounded-2xl border border-line bg-white"
        />
      ) : (
        <div className="card max-w-xl">
          <h2 className="text-lg font-bold">Raport nie jest jeszcze podłączony</h2>
          <p className="mt-2 text-muted">
            Tu pojawi się raport Power BI z przeglądem wydatków. Bieżącą analizę z wyborem dat
            znajdziesz na dashboardzie.
          </p>
        </div>
      )}
    </>
  );
}
