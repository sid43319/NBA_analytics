import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-2xl px-6 py-32 text-center">
      <p className="font-display text-6xl font-extrabold uppercase">Player not found</p>
      <p className="mt-4 text-muted">That player isn&apos;t in the dataset. Try the search above.</p>
      <Link href="/" className="mt-8 inline-block rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-bg">
        Back to the board
      </Link>
    </div>
  );
}
