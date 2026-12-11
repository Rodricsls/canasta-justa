import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Cotizacion, GrupoResumen } from "../api";
import { type Eleccion, nombreConPresentacion } from "../lib/eleccion";
import { Cargando } from "./Estados";
import { fecha, pct, q, unidad } from "../lib/formato";
import { useCadenas } from "../lib/hooks";

interface Props {
  cotizacion: Cotizacion;
  /** Si se pasa, los ambiguos muestran sus opciones como botones. Recibe una elección por ambiguo. */
  alElegir?: (elecciones: Eleccion[]) => void;
  eligiendo?: boolean;
  acciones?: ReactNode;
}

/** Resultado de una cotización tal como lo da la API: el front no recalcula ningún monto. */
export function ResultadoCotizacion({ cotizacion: c, alElegir, eligiendo, acciones }: Props) {
  const { nombre } = useCadenas();
  const resueltos = c.items.filter((i) => i.estado === "resuelto");
  const ambiguos = c.items.filter((i) => i.estado === "ambiguo");
  const noEncontrados = c.items.filter((i) => i.estado === "no_encontrado");
  const textoDe = (indice: number) => c.items.find((i) => i.indice === indice)?.nombre ?? c.items.find((i) => i.indice === indice)?.texto ?? `#${indice}`;
  const cadenasOrden = [...c.por_cadena].sort((a, b) => a.total_comparable - b.total_comparable);
  const hayTienda = resueltos.length > 0 && c.tienda_unica.cadena_id;
  // Una opción por ambiguo. Con todos elegidos se recotiza una sola vez (~7 s); antes, la
  // persona puede recalcular con lo que lleve. Se limpia con cada cotización nueva.
  const [seleccion, setSeleccion] = useState<Record<number, GrupoResumen>>({});
  useEffect(() => setSeleccion({}), [c]);
  const elecciones = (sel: Record<number, GrupoResumen>): Eleccion[] =>
    ambiguos.filter((a) => sel[a.indice]).map((a) => ({ item: a, opcion: sel[a.indice] }));
  const elegir = (indice: number, opcion: GrupoResumen) => {
    const nueva = { ...seleccion, [indice]: opcion };
    setSeleccion(nueva);
    if (ambiguos.every((a) => nueva[a.indice])) alElegir?.(elecciones(nueva));
  };
  const elegidos = ambiguos.filter((a) => seleccion[a.indice]).length;

  return (
    <section className={`resultado${eligiendo ? " recalculando" : ""}`} aria-label="Resultado de la cotización" aria-busy={eligiendo || undefined}>
      {hayTienda ? (
        <div className="tarjeta destacado">
          <p className="sobretitulo">La compra completa te sale más barata en</p>
          <h2 className="ganador">
            {nombre(c.tienda_unica.cadena_id)} <span className="monto-grande">{q(c.tienda_unica.total_comparable)}</span>
          </h2>
          {c.tienda_unica.ahorro_vs_mas_cara > 0 ? (
            <p className="ahorro">
              <span className="ahorro-pill">
                Ahorras <strong>{q(c.tienda_unica.ahorro_vs_mas_cara)}</strong>
                {c.tienda_unica.ahorro_pct != null && <> ({pct(c.tienda_unica.ahorro_pct)})</>}
              </span>
              frente a la cadena más cara.
            </p>
          ) : c.por_cadena.length === 1 ? (
            <p>Estás cotizando en una sola cadena.</p>
          ) : (
            <p>Las cadenas cuestan lo mismo para esta lista.</p>
          )}
          <p className="texto-suave chico">
            Comparamos solo los productos que hay en todas las cadenas, por precio unitario. Precios del {fecha(c.fecha_precios)}.
          </p>
          {acciones && <div className="fila">{acciones}</div>}
        </div>
      ) : (
        <div className="tarjeta">
          {resueltos.length > 0 ? (
            <>
              <strong>No hay productos que estén en todas las cadenas para comparar.</strong>
              <p className="texto-suave">Abajo ves en qué cadena hay cada uno y cuánto cuesta.</p>
            </>
          ) : c.items.length === 0 ? (
            <>
              <strong>No encontramos productos en tu lista.</strong>
              <p className="texto-suave">Escribe lo que comprarías en el súper, por ejemplo: 2 litros de leche, arroz, papel higiénico.</p>
            </>
          ) : (
            <>
              <strong>Todavía no hay productos para comparar.</strong>
              <p className="texto-suave">Resuelve los pendientes de abajo o escribe la lista de otra forma.</p>
            </>
          )}
          {acciones && c.items.length > 0 && <div className="fila">{acciones}</div>}
        </div>
      )}

      {ambiguos.length > 0 && (
        <div className="tarjeta aviso-amable">
          <h3>¿Cuál quisiste decir?</h3>
          {ambiguos.map((it) => (
            <div key={`a-${it.texto}-${it.indice}`} className="ambiguo">
              <p>
                Para <strong>“{it.texto}”</strong> encontramos varias opciones:
              </p>
              <div className="opciones">
                {(it.opciones ?? []).map((o) => {
                  const barato = o.precios.filter((p) => p.disponible && p.precio != null).sort((a, b) => (a.precio ?? 0) - (b.precio ?? 0))[0];
                  const marcada = seleccion[it.indice]?.grupo_id === o.grupo_id;
                  const esta = eligiendo && marcada;
                  return (
                    <button
                      key={o.grupo_id}
                      type="button"
                      className={`opcion-boton${marcada ? " opcion-elegida" : ""}`}
                      aria-pressed={marcada}
                      disabled={!alElegir || eligiendo}
                      onClick={() => elegir(it.indice, o)}
                    >
                      <strong>{nombreConPresentacion(o)}</strong>
                      {esta ? (
                        <small className="opcion-cargando">
                          <span className="spinner" aria-hidden="true" /> Recalculando…
                        </small>
                      ) : (
                        <small className="texto-suave">
                          {barato ? `desde ${q(barato.precio)} ${unidad(barato.precio_unitario, barato.unidad_referencia) && `· ${unidad(barato.precio_unitario, barato.unidad_referencia)}`}` : "sin precio hoy"}
                        </small>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          {ambiguos.length > 1 && !eligiendo && (
            <div className="fila fila-separada">
              <span className="texto-suave chico">
                Elegiste {elegidos} de {ambiguos.length}. Al elegir todos, recalculamos.
              </span>
              {elegidos > 0 && (
                <button type="button" className="boton" onClick={() => alElegir?.(elecciones(seleccion))}>
                  Recalcular con lo elegido
                </button>
              )}
            </div>
          )}
          {eligiendo && <Cargando texto="Recalculando con tu elección…" />}
        </div>
      )}

      {noEncontrados.length > 0 && (
        <div className="tarjeta aviso-amable">
          <h3>No encontramos</h3>
          <ul className="lista-simple">
            {noEncontrados.map((it) => (
              <li key={`n-${it.texto}-${it.indice}`}>“{it.texto}”</li>
            ))}
          </ul>
          <p className="texto-suave chico">Prueba escribirlo de otra forma o búscalo en la pestaña Buscar.</p>
        </div>
      )}

      {c.combinacion.asignacion.length > 0 && (
        <div className="tarjeta">
          <h3>¿Y si divides la compra?</h3>
          {c.combinacion.ahorro_adicional > 0 ? (
            <p>
              Comprando cada producto donde está más barato pagas <strong>{q(c.combinacion.total)}</strong>: ahorras{" "}
              <strong>{q(c.combinacion.ahorro_adicional)}</strong> más que en una sola tienda.
            </p>
          ) : (
            <p>Dividir la compra no te ahorra más: conviene ir a una sola tienda ({q(c.combinacion.total)}).</p>
          )}
          {c.combinacion.ahorro_adicional > 0 && (
            <ul className="lista-simple">
              {c.combinacion.asignacion.map((a) => (
                <li key={a.indice}>
                  {textoDe(a.indice)} → <strong>{nombre(a.cadena_id)}</strong>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {c.por_cadena.length > 0 && resueltos.length > 0 && (
        <div className="totales">
          {cadenasOrden.map((t) => (
            <div key={t.cadena_id} className={`tarjeta total${t.cadena_id === c.tienda_unica.cadena_id && hayTienda ? " total-ganador" : ""}`}>
              <h4>{nombre(t.cadena_id)}</h4>
              <p className="monto-grande">{q(t.total_comparable)}</p>
              <p className="texto-suave chico">total comparable</p>
              {t.total_disponible !== t.total_comparable && (
                <p className="chico">
                  Todo lo que tiene: <strong>{q(t.total_disponible)}</strong>
                </p>
              )}
              {t.faltantes.length > 0 ? (
                <p className="chico falta">No tiene: {t.faltantes.map(textoDe).join(", ")}</p>
              ) : (
                <p className="chico texto-suave">Tiene todo</p>
              )}
            </div>
          ))}
        </div>
      )}

      {resueltos.length > 0 && (
        <div className="tarjeta tabla-contenedor">
          <h3>Detalle por producto</h3>
          <table className="tabla">
            <thead>
              <tr>
                <th scope="col">Producto</th>
                {c.por_cadena.map((t) => (
                  <th scope="col" key={t.cadena_id} className="num">
                    {nombre(t.cadena_id)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {resueltos.map((it) => (
                <tr key={it.indice}>
                  <th scope="row">
                    {it.grupo_id != null ? <Link to={`/producto/${it.grupo_id}`}>{it.nombre ?? it.texto}</Link> : it.nombre ?? it.texto}
                    <div className="chico texto-suave">
                      {it.cantidad ?? 1} ×{it.texto !== it.nombre && <> · “{it.texto}”</>}
                    </div>
                    <div className="etiquetas">
                      {it.equivalente && <span className="etiqueta" title="No indicaste marca: elegimos el más barato de cada cadena">Equivalente</span>}
                      {it.presentacion_por_confirmar && (
                        <span className="etiqueta etiqueta-aviso" title="Revisa que esta presentación sea la que quieres">
                          Confirma: {it.presentacion_por_confirmar}
                        </span>
                      )}
                    </div>
                  </th>
                  {c.por_cadena.map((t) => {
                    const p = it.por_cadena?.find((x) => x.cadena_id === t.cadena_id);
                    return (
                      <td key={t.cadena_id} className="num">
                        {p?.disponible ? (
                          <>
                            <strong>{q(p.subtotal)}</strong>
                            <div className="chico texto-suave" title={p.nombre_en_cadena ?? undefined}>
                              {q(p.precio)} c/u
                            </div>
                            {it.equivalente && p.nombre_en_cadena && <div className="chico texto-suave">{p.nombre_en_cadena}</div>}
                          </>
                        ) : (
                          <span className="falta chico">No lo tiene</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
