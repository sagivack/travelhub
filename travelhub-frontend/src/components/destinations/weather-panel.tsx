import { formatDate, formatMeasure } from "@/lib/format";
import type { ExternalBlock, Weather } from "@/types/api";

export function WeatherPanel({ weather }: { weather: ExternalBlock<Weather> }) {
  const { data, message } = weather;
  return (
    <section aria-labelledby="meteo">
      <h2 id="meteo" className="mb-4 text-2xl font-extrabold tracking-tight">
        Météo
      </h2>
      {!data ? (
        <p className="text-muted-foreground">{message ?? "La météo n'est pas disponible."}</p>
      ) : (
        <>
          <div className="rounded-lg bg-ink p-5 text-white">
            <p className="text-sm">En ce moment</p>
            <p className="text-5xl font-extrabold tracking-tight tabular-nums">
              {formatMeasure(data.current.temperature, "°C")}
            </p>
            <p className="mt-1 font-semibold text-signal">{data.current.description}</p>
            <p className="mt-3 text-sm">
              Ressenti {formatMeasure(data.current.apparentTemperature, "°C")}, vent{" "}
              {formatMeasure(data.current.windSpeed, "km/h")}
            </p>
          </div>
          {data.message && <p className="mt-4 text-sm text-muted-foreground">{data.message}</p>}
          {data.daily.length > 0 && (
            <>
              <h3 className="mt-5 text-sm font-semibold">Pendant le séjour</h3>
              <ul className="divide-y divide-border">
                {data.daily.map((day) => (
                  <li key={day.date} className="py-2.5 text-sm">
                    <div className="flex justify-between gap-4 font-semibold tabular-nums">
                      <span>{formatDate(day.date)}</span>
                      <span>
                        {formatMeasure(day.temperatureMin)} à {formatMeasure(day.temperatureMax, "°C")}
                      </span>
                    </div>
                    <p className="text-muted-foreground">
                      {day.description}, {formatMeasure(day.precipitationSum, "mm")}
                    </p>
                  </li>
                ))}
              </ul>
            </>
          )}
          <p className="mt-3 text-xs text-muted-foreground">Source : Open-Meteo</p>
        </>
      )}
    </section>
  );
}
