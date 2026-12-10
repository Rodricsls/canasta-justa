import { Link } from "react-router-dom";
import type { GrupoResumen } from "../api";
import { q, unidad } from "../lib/formato";
import { useCadenas } from "../lib/hooks";
import { AgregarACanasta } from "./AgregarACanasta";

/** Un producto (grupo) con su precio en cada cadena; resalta el más barato por unidad. */
export function TarjetaProducto({ grupo, extra }: { grupo: GrupoResumen & { confianza?: number }; extra?: React.ReactNode }) {
  const { nombre } = useCadenas();
  const disponibles = grupo.precios.filter((p) => p.disponible && p.precio != null);
  const mejor = disponibles.reduce<number | null>((m, p) => {
    const v = p.precio_unitario ?? p.precio ?? Infinity;
    return m === null || v < m ? v : m;
  }, null);
  return (
    <article className="tarjeta producto">
      <div className="producto-cabecera">
        {grupo.imagen_url ? <img src={grupo.imagen_url} alt="" className="producto-img" loading="lazy" /> : <div className="producto-img vacia" aria-hidden="true">🛒</div>}
        <div>
          <h3>
            <Link to={`/producto/${grupo.grupo_id}`}>{grupo.nombre}</Link>
          </h3>
          <p className="texto-suave">
            {[grupo.marca, grupo.presentacion].filter(Boolean).join(" · ")}
            {grupo.confianza !== undefined && <span className="etiqueta"> {Math.round(grupo.confianza * 100)} % de coincidencia</span>}
          </p>
        </div>
      </div>
      <ul className="precios">
        {grupo.precios.map((p) => {
          const v = p.precio_unitario ?? p.precio;
          const esMejor = p.disponible && v != null && v === mejor && disponibles.length > 1;
          return (
            <li key={p.cadena_id} className={esMejor ? "mejor" : undefined}>
              <span className="cadena">{nombre(p.cadena_id)}</span>
              {p.disponible && p.precio != null ? (
                <span className="monto">
                  {q(p.precio)}
                  {p.precio_regular != null && p.precio_regular > p.precio && <s className="texto-suave"> {q(p.precio_regular)}</s>}
                  <small className="texto-suave">{unidad(p.precio_unitario, p.unidad_referencia)}</small>
                </span>
              ) : (
                <span className="texto-suave">No disponible</span>
              )}
              {esMejor && <span className="etiqueta etiqueta-exito">Más barato</span>}
            </li>
          );
        })}
      </ul>
      <div className="fila">
        <AgregarACanasta grupoId={grupo.grupo_id} nombre={grupo.nombre} compacto />
        {extra}
      </div>
    </article>
  );
}
