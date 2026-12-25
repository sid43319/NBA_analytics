import faces from "@/data/faces.json";

export const metadata = { title: "Photo credits · NBA Value Calculator" };

type Credit = { name: string; author: string; license: string; url: string };

export default function Credits() {
  const list = Object.entries(faces as Record<string, Credit>).sort((a, b) => a[1].name.localeCompare(b[1].name));
  return (
    <div className="mx-auto max-w-7xl px-6 pb-24">
      <section className="pt-16 pb-10">
        <h1 className="font-display text-6xl font-extrabold uppercase leading-[0.88] tracking-tight">Photo credits</h1>
        <p className="mt-6 max-w-xl text-muted">
          The small player faces are cropped and resized from these free-license photos on Wikimedia Commons. Each crop keeps its
          photo&apos;s license.
        </p>
      </section>
      <ul className="gap-x-10 text-sm sm:columns-2 lg:columns-3">
        {list.map(([id, c]) => (
          <li key={id} className="mb-3 break-inside-avoid">
            <a href={c.url} target="_blank" rel="noreferrer" className="font-semibold underline-offset-4 hover:underline">
              {c.name}
            </a>
            <span className="block text-xs text-muted">
              {c.author} · {c.license}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
