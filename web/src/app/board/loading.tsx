export default function Loading() {
  return (
    <div className="mx-auto max-w-7xl animate-pulse px-6 pt-16">
      <div className="h-3 w-40 rounded bg-surface-2" />
      <div className="mt-6 h-40 w-full max-w-xl rounded-2xl bg-surface-2" />
      <div className="mt-16 grid gap-5 md:grid-cols-3">
        {Array.from({ length: 3 }, (_, i) => (
          <div key={i} className="h-80 rounded-3xl bg-surface-2" />
        ))}
      </div>
    </div>
  );
}
