import { Wallet } from "lucide-react";
import Link from "next/link";

export function Logo({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="flex items-center gap-2 text-lg font-extrabold tracking-tight">
      <Wallet className="text-brand-dark" aria-hidden />
      Budżet studencki
    </Link>
  );
}
