import "@fontsource-variable/inter";
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Budżet studencki", template: "%s · Budżet studencki" },
  description: "Dociągnij do pierwszego. Bez stresu. Darmowa aplikacja do budżetu studenckiego.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pl">
      <body>{children}</body>
    </html>
  );
}
