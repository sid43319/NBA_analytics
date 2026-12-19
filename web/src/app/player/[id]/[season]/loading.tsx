export default function Loading() {
  return (
    <div className="animate-pulse">
      <div className="h-[420px] bg-gradient-to-r from-surface-2 to-transparent" />
      <div className="mx-auto mt-14 grid max-w-7xl grid-cols-3 gap-8 px-6 md:grid-cols-6">
        {Array.from({ length: 6 }, (_, i) => (
          <div key={i} className="h-16 rounded-xl bg-surface-2" />
        ))}
      </div>
    </div>
  );
}
