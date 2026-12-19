import type { Metadata } from "next";
import { Barlow_Condensed, Inter } from "next/font/google";
import Link from "next/link";
import SearchBox from "@/components/SearchBox";
import "./globals.css";

const inter = Inter({ variable: "--font-inter", subsets: ["latin", "latin-ext"] });
const display = Barlow_Condensed({
  variable: "--font-barlow",
  subsets: ["latin", "latin-ext"],
  weight: ["500", "600", "700", "800"],
});

export const metadata: Metadata = {
  title: "NBA Analytics Lab",
  description: "Player trade value, season stats, and comparable trades.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${display.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <header className="sticky top-0 z-40 border-b border-line bg-bg/75 backdrop-blur-xl">
          <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-6">
            <Link href="/" className="flex items-center gap-2.5 shrink-0">
              <span className="grid h-8 w-8 place-items-center rounded-full bg-gold text-bg font-display text-lg font-extrabold leading-none">
                L
              </span>
              <span className="font-display text-xl font-bold tracking-wide uppercase">
                Analytics <span className="text-gold">Lab</span>
              </span>
            </Link>
            <div className="ml-auto w-full max-w-md">
              <SearchBox />
            </div>
          </div>
        </header>
        <main className="flex-1">{children}</main>
        <footer className="border-t border-line">
          <div className="mx-auto max-w-7xl px-6 py-8 text-xs text-dim">
            Stats from nba_api. Trade value from the Analytics Lab model. Player photos from Wikimedia
            Commons, credited on each page. Not affiliated with the NBA.
          </div>
        </footer>
      </body>
    </html>
  );
}
