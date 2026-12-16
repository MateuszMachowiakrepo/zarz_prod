import type { NextConfig } from "next";

// Przeglądarka rozmawia tylko z Next.js, a /api trafia stąd do Flaska. Dzięki temu
// ciasteczko z tokenem działa w jednej domenie i nie potrzebujemy CORS.
// Uwaga: adres jest zapisywany w trakcie budowania (next build).
const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:5000";

const config: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: __dirname,
  turbopack: { root: __dirname },
  poweredByHeader: false,
  // Odpowiedź chatbota może trwać dłużej niż domyślne 30 s.
  experimental: { proxyTimeout: 120_000 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        ],
      },
    ];
  },
};

export default config;
