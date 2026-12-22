import type { CountryInfo, ExternalBlock } from "@/types/api";

export function CountryPanel({ country }: { country: ExternalBlock<CountryInfo> }) {
  const { data, message } = country;
  const rows = data
    ? [
        ["Nom local", data.native],
        ["Capitale", data.capital],
        ["Continent", data.continent],
        ["Monnaie", data.currencies?.join(", ")],
        ["Langues", data.languages?.join(", ")],
      ].filter(([, value]) => value)
    : [];

  return (
    <section aria-labelledby="pays">
      <h2 id="pays" className="mb-4 text-2xl font-extrabold tracking-tight">
        {data ? `${data.name} ${data.emoji ?? ""}` : "Pays"}
      </h2>
      {!data ? (
        <p className="text-muted-foreground">{message ?? "Les informations du pays ne sont pas disponibles."}</p>
      ) : (
        <>
          <dl className="space-y-2">
            {rows.map(([label, value]) => (
              <div key={label} className="grid grid-cols-[6rem_1fr] gap-3 text-sm">
                <dt className="text-muted-foreground">{label}</dt>
                <dd className="font-semibold">{value}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-xs text-muted-foreground">Source : Countries</p>
        </>
      )}
    </section>
  );
}
