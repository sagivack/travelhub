/** Titre de page, avec un emplacement facultatif pour les actions. */
export function PageTitle({ children, actions }: { children: React.ReactNode; actions?: React.ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
      <h1 className="min-w-0 text-4xl font-extrabold tracking-tight break-words text-balance">{children}</h1>
      {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
    </div>
  );
}
