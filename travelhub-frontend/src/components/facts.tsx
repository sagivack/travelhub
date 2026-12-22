/** Bandeau d'informations clés sous le titre d'une page. */
export function Facts({ items }: { items: [label: string, value: string][] }) {
  return (
    <dl className="mb-6 flex flex-wrap gap-x-12 gap-y-4 border-y py-5">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-sm text-muted-foreground">{label}</dt>
          <dd className="font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
