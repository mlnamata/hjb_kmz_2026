import type { Metadata } from "next";
import "./globals.css";
import TopBar from "@/components/TopBar";

export const metadata: Metadata = {
  title: "Komplikace mezi řádky",
  description: "Návrh stupně pooperační komplikace (Clavien–Dindo) s důkazem v textu – podpůrný nástroj, ne diagnostika.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="cs">
      <body>
        <TopBar />
        <main className="wrap">{children}</main>
      </body>
    </html>
  );
}
