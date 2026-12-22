import Form from "next/form";
import Link from "next/link";

import { FormField, SelectField } from "@/components/form-field";
import { Button } from "@/components/ui/button";
import { STATUS_LABELS } from "@/lib/format";
import { hasActiveFilters, TRIP_ORDERINGS, type TripFilters } from "@/lib/trip-filters";

/**
 * Filtres écrits dans l'URL (/voyages?status=planned) : la page se partage et se recharge
 * sans rien perdre, et reste un Server Component.
 */
export function TripFilterForm({ filters }: { filters: TripFilters }) {
  return (
    <Form action="/voyages" className="grid items-end gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <FormField name="search" label="Titre ou ville" type="search" defaultValue={filters.search} />
      <FormField name="country" label="Pays" type="search" defaultValue={filters.country} />
      <SelectField
        name="status"
        label="Statut"
        defaultValue={filters.status}
        options={{ "": "Tous les statuts", ...STATUS_LABELS }}
      />
      <SelectField name="ordering" label="Trier par" defaultValue={filters.ordering} options={TRIP_ORDERINGS} />
      <div className="flex flex-wrap gap-3 sm:col-span-2 lg:col-span-4">
        <Button type="submit" variant="outline">
          Filtrer
        </Button>
        {hasActiveFilters(filters) && (
          <Button asChild variant="ghost">
            <Link href="/voyages">Effacer les filtres</Link>
          </Button>
        )}
      </div>
    </Form>
  );
}
