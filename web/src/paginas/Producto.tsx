import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { AgregarACanasta } from "../componentes/AgregarACanasta";
import { Cargando, MensajeError, Vacio } from "../componentes/Estados";
import { GraficaLineas } from "../componentes/GraficaLineas";
import { fecha, q, unidad } from "../lib/formato";
import { useCadenas, useCarga } from "../lib/hooks";

export function Producto() {
  const id = Number(useParams().id);
  const { nombre } = useCadenas();
  const { datos: g, error, cargando, recargar } = useCarga(() => api.producto(id), [id]);

  if (!Number.isInteger(id)) return <Vacio titulo="Ese enlace de producto no es válido" />;
  if (cargando) return <Cargando texto="Cargando producto…" />;
  if (error || !g) return <MensajeError error={error} reintentar={recargar} />;

  const cadenas = [...new Set(g.historial.map((h) => h.cadena_id))];
  const series = cadenas.map((c) => ({
    nombre: nombre(c),
    puntos: g.historial.filter((h) => h.cadena_id === c).map((h) => ({ x: h.fecha, y: h.precio })),
  }));

  return (
    <div className="pila-grande">
      <Link to="/?modo=buscar" className="volver">← Buscar otro producto</Link>
      <header className="tarjeta producto-detalle">
        {g.imagen_url ? <img src={g.imagen_url} alt="" className="producto-img grande" /> : <div className="producto-img grande vacia" aria-hidden="true">🛒</div>}
        <div className="pila">
          <h1>{g.nombre}</h1>
          <p className="texto-suave">{[g.marca, g.presentacion, g.categoria.replace("_", " ")].filter(Boolean).join(" · ")}</p>
          <div><AgregarACanasta grupoId={g.grupo_id} nombre={g.nombre} /></div>
        </div>
      </header>

      <section className="tarjeta tabla-contenedor">
        <h2>Precio hoy por cadena</h2>
        <table className="tabla">
          <thead>
            <tr>
              <th scope="col">Cadena</th>
              <th scope="col" className="ocultar-movil">Como aparece</th>
              <th scope="col" className="num">Precio</th>
              <th scope="col" className="num">Por unidad</th>
            </tr>
          </thead>
          <tbody>
            {g.precios.map((p) => (
              <tr key={p.cadena_id}>
                <th scope="row">
                  {nombre(p.cadena_id)}
                  <div className="solo-movil chico texto-suave">{p.nombre_en_cadena}</div>
                </th>
                <td className="ocultar-movil">
                  {p.url ? <a href={p.url} target="_blank" rel="noopener noreferrer">{p.nombre_en_cadena}</a> : p.nombre_en_cadena}
                  {p.fecha && <div className="chico texto-suave">al {fecha(p.fecha)}</div>}
                </td>
                <td className="num">
                  {p.disponible ? (
                    <>
                      <strong>{q(p.precio)}</strong>
                      {p.precio_regular != null && p.precio != null && p.precio_regular > p.precio && <div className="chico texto-suave"><s>{q(p.precio_regular)}</s> oferta</div>}
                    </>
                  ) : (
                    <span className="falta chico">No disponible</span>
                  )}
                </td>
                <td className="num chico">{unidad(p.precio_unitario, p.unidad_referencia) || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="tarjeta">
        <h2>Historial de precios</h2>
        {g.historial.length === 0 ? (
          <Vacio titulo="Aún no hay historial">El historial empieza con la primera fotografía de precios.</Vacio>
        ) : (
          <GraficaLineas titulo={`Historial de precios de ${g.nombre}`} series={series} />
        )}
      </section>
    </div>
  );
}
