// Formato de montos: el front NO recalcula, solo muestra lo que da la API (Q con 2 decimales).
const quetzales = new Intl.NumberFormat("es-GT", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function q(monto: number | null | undefined): string {
  if (monto === null || monto === undefined || Number.isNaN(monto)) return "—";
  return `Q${quetzales.format(monto)}`;
}

export function pct(valor: number | null | undefined): string {
  if (valor === null || valor === undefined || Number.isNaN(valor)) return "—";
  return `${quetzales.format(valor)} %`;
}

const fechaLarga = new Intl.DateTimeFormat("es-GT", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** "2026-12-10" → "10 dic 2026" (sin desfase de zona horaria). */
export function fecha(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso);
  return Number.isNaN(d.getTime()) ? iso : fechaLarga.format(d);
}

export function unidad(precioUnitario: number | null | undefined, ref: string | null | undefined): string {
  if (precioUnitario == null || !ref) return "";
  return `${q(precioUnitario)} / ${ref}`;
}
