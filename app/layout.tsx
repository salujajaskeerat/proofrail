import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "ProofRail — Auditable private-fund workflows",
  description: "A real contract case demonstrating reviewable agent orchestration and exact fund math.",
  icons: { icon: "/favicon.svg" },
  openGraph: {
    title: "ProofRail — Auditable private-fund workflows",
    description: "Reviewable agent orchestration and exact fund math, grounded in a filed agreement.",
    images: ["/proofrail-social.png"],
  },
  twitter: { card: "summary_large_image", images: ["/proofrail-social.png"] },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
