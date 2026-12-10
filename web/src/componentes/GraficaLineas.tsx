import { q, fecha } from "../lib/formato";

export interface Serie {
  nombre: string;
  puntos: { x: string; y: number }[];
}

const COLORES = ["#9693ff", "#ff6d18", "#ececf4", "#5d5ab8"]; // paleta de HunterPrice, legible en modo oscuro

/** Gráfica de líneas en SVG sin dependencias (historial de precios o de totales). */
export function GraficaLineas({ series, titulo }: { series: Serie[]; titulo: string }) {
  const fechas = [...new Set(series.flatMap((s) => s.puntos.map((p) => p.x)))].sort();
  const valores = series.flatMap((s) => s.puntos.map((p) => p.y));
  if (fechas.length === 0 || valores.length === 0) return null;
  const W = 600, H = 220, M = { i: 64, d: 16, a: 16, b: 32 };
  let min = Math.min(...valores), max = Math.max(...valores);
  if (min === max) { min -= 1; max += 1; }
  const pad = (max - min) * 0.15;
  min -= pad; max += pad;
  const x = (f: string) => M.i + (fechas.length === 1 ? (W - M.i - M.d) / 2 : (fechas.indexOf(f) / (fechas.length - 1)) * (W - M.i - M.d));
  const y = (v: number) => M.a + (1 - (v - min) / (max - min)) * (H - M.a - M.b);
  const marcas = [min + pad, (min + max) / 2, max - pad];
  return (
    <figure className="grafica">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={titulo}>
        {marcas.map((m) => (
          <g key={m}>
            <line x1={M.i} x2={W - M.d} y1={y(m)} y2={y(m)} className="grafica-guia" />
            <text x={M.i - 8} y={y(m) + 4} textAnchor="end" className="grafica-texto">{q(m)}</text>
          </g>
        ))}
        {fechas.map((f, i) =>
          fechas.length <= 8 || i % Math.ceil(fechas.length / 8) === 0 ? (
            <text key={f} x={x(f)} y={H - 10} textAnchor="middle" className="grafica-texto">{fecha(f).replace(/ \d{4}$/, "")}</text>
          ) : null,
        )}
        {series.map((s, i) => {
          const pts = [...s.puntos].sort((a, b) => a.x.localeCompare(b.x));
          const color = COLORES[i % COLORES.length];
          return (
            <g key={s.nombre}>
              <polyline fill="none" stroke={color} strokeWidth={2.5} points={pts.map((p) => `${x(p.x)},${y(p.y)}`).join(" ")} />
              {pts.map((p) => (
                <circle key={p.x} cx={x(p.x)} cy={y(p.y)} r={4} fill={color}>
                  <title>{`${s.nombre} · ${fecha(p.x)} · ${q(p.y)}`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <figcaption className="leyenda">
        {series.map((s, i) => (
          <span key={s.nombre}><i style={{ background: COLORES[i % COLORES.length] }} />{s.nombre}</span>
        ))}
      </figcaption>
    </figure>
  );
}
