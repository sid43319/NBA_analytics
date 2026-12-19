import type { Metadata } from "next";
import { Barlow_Condensed, Inter } from "next/font/google";
import Link from "next/link";
import SearchBox from "@/components/SearchBox";
import Logo from "@/components/Logo";
import "./globals.css";

const inter = Inter({ variable: "--font-inter", subsets: ["latin", "latin-ext"] });
const display = Barlow_Condensed({
  variable: "--font-barlow",
  subsets: ["latin", "latin-ext"],
  weight: ["500", "600", "700", "800"],
});

export const metadata: Metadata = {
  title: "NBA Value Calculator",
  description: "Player trade value, season stats, awards, and comparable trades.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${display.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <header className="sticky top-0 z-40 border-b border-line bg-bg/75 backdrop-blur-xl">
          <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-6">
            <Link href="/" className="group flex shrink-0 items-center gap-2.5">
              <span className="transition-transform duration-500 group-hover:rotate-[200deg]">
                <Logo />
              </span>
              <span className="font-display text-xl font-bold uppercase tracking-wide">
                Basketball <span className="text-[#F07A1A]">Lab</span>
              </span>
            </Link>
            <nav className="hidden items-center gap-1 text-sm md:flex">
              <Link href="/" className="rounded-full px-3 py-1.5 text-muted transition hover:bg-white/5 hover:text-ink">
                Home
              </Link>
              <Link href="/board" className="rounded-full px-3 py-1.5 text-muted transition hover:bg-white/5 hover:text-ink">
                Trade value board
              </Link>
            </nav>
            <div className="ml-auto w-full max-w-md">
              <SearchBox />
            </div>
          </div>
        </header>
        <main className="flex-1">{children}</main>
        <footer className="border-t border-line">
          <div className="mx-auto max-w-7xl px-6 py-8 text-xs text-dim">
            Stats and awards from NBA.com via nba_api. Trade value from the NBA Value Calculator model. Player photos from
            Wikimedia Commons, credited where shown. Not affiliated with the NBA.
          </div>
        </footer>
      </body>
    </html>
  );
}
