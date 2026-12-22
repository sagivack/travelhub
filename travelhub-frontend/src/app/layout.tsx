import "@fontsource-variable/archivo/index.css";
import "./globals.css";

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: { default: "TravelHub", template: "%s | TravelHub" },
  description: "Planifiez vos voyages, vos étapes et vos activités, seul ou à plusieurs.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr-CA">
      <body className="min-h-dvh">{children}</body>
    </html>
  );
}
