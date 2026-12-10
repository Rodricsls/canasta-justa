import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, type Aviso, type Canasta as TCanasta } from "../api";
import { Cargando, MensajeError, Vacio } from "../componentes/Estados";
import { GraficaLineas } from "../componentes/GraficaLineas";
import { Modal } from "../componentes/Modal";
import { Vidrio } from "../componentes/Vidrio";
import { ResultadoCotizacion } from "../componentes/ResultadoCotizacion";
import { estaRecordada, hayEspacio, MAX_CANASTAS, olvidarCanasta, recordarCanasta } from "../lib/canastasGuardadas";
import { fecha, q } from "../lib/formato";
import { useCadenas, useCanastasGuardadas, useCarga } from "../lib/hooks";

export function Canasta() {
  const id = useParams().id ?? "";
  const { datos: canasta, error, cargando, recargar, setDatos } = useCarga(() => api.canasta(id), [id]);
  const guardadas = useCanastasGuardadas();

  // Mantener el nombre recordado al día si la canasta está en este navegador.
  useEffect(() => {
    if (canasta && estaRecordada(canasta.id)) recordarCanasta({ id: canasta.id, nombre: canasta.nombre });
  }, [canasta]);

  if (cargando && !canasta) return <Cargando texto="Cargando canasta…" />;
  if (error || !canasta) {
    return (
      <div className="pila-grande">
        <MensajeError error={error} reintentar={recargar} />
        <Link to="/canastas" className="volver">← Mis canastas</Link>
      </div>
    );
  }
  return <DetalleCanasta canasta={canasta} setCanasta={setDatos} recordada={guardadas.some((g) => g.id === canasta.id)} />;
}

function DetalleCanasta({ canasta, setCanasta, recordada }: { canasta: TCanasta; setCanasta: (c: TCanasta) => void; recordada: boolean }) {
  const { cadenas, nombre: nombreCadena } = useCadenas();
  const navegar = useNavigate();
  const recienCreada = Boolean((useLocation().state as { recienCreada?: boolean } | null)?.recienCreada);
  const [errorAccion, setErrorAccion] = useState<unknown>();
  const [ocupado, setOcupado] = useState(false);
  const [confirmarBorrar, setConfirmarBorrar] = useState(false);
  const [copiado, setCopiado] = useState(false);
  const [nombre, setNombre] = useState(canasta.nombre);
  useEffect(() => {
    setNombre(canasta.nombre);
  }, [canasta.nombre]);
  // Aviso breve al llegar desde "Guardar como canasta"; se oculta solo.
  const [toast, setToast] = useState(recienCreada);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(false), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const enlace = `${window.location.origin}/canasta/${canasta.id}`;
  // La cotización y el historial se vuelven a pedir cuando cambian productos o cadenas.
  const firma = JSON.stringify([canasta.items.map((i) => [i.grupo_id, i.cantidad]), canasta.excluir_cadenas]);
  const cot = useCarga(
    () => (canasta.items.length ? api.cotizacionCanasta(canasta.id) : Promise.resolve(undefined)),
    [canasta.id, firma],
  );
  const historial = useCarga(() => api.historialCanasta(canasta.id), [canasta.id]);
  const avisos = useCarga(() => api.avisos(canasta.id), [canasta.id]);

  const accion = async (fn: () => Promise<TCanasta | void>) => {
    setOcupado(true);
    setErrorAccion(undefined);
    try {
      const r = await fn();
      if (r) setCanasta(r);
    } catch (e) {
      setErrorAccion(e);
    } finally {
      setOcupado(false);
    }
  };

  const guardarNombre = () => {
    const n = nombre.trim();
    if (!n || n === canasta.nombre) return setNombre(canasta.nombre);
    void accion(() => api.cambiarCanasta(canasta.id, { nombre: n }));
  };

  const alternarCadena = (cadenaId: string) => {
    const excl = canasta.excluir_cadenas.includes(cadenaId)
      ? canasta.excluir_cadenas.filter((c) => c !== cadenaId)
      : [...canasta.excluir_cadenas, cadenaId];
    if (cadenas.length && excl.length >= cadenas.length) {
      setErrorAccion(new Error("Deja al menos una cadena para poder cotizar."));
      return;
    }
    void accion(() => api.cambiarCanasta(canasta.id, { excluir_cadenas: excl }));
  };

  const borrar = async () => {
    setOcupado(true);
    try {
      await api.borrarCanasta(canasta.id);
      olvidarCanasta(canasta.id);
      navegar("/canastas", { replace: true });
    } catch (e) {
      setErrorAccion(e);
      setConfirmarBorrar(false);
    } finally {
      setOcupado(false);
    }
  };

  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(enlace);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 2000);
    } catch {
      window.prompt("Copia el enlace de tu canasta:", enlace);
    }
  };

  const marcar = async (a: Aviso) => {
    try {
      const nuevo = await api.marcarAviso(canasta.id, a.id, !a.leido);
      const lista = (avisos.datos ?? []).map((x) => (x.id === nuevo.id ? nuevo : x));
      avisos.setDatos(lista);
      setCanasta({ ...canasta, avisos_no_leidos: lista.filter((x) => !x.leido).length });
    } catch (e) {
      setErrorAccion(e);
    }
  };

  const noLeidos = avisos.datos ? avisos.datos.filter((a) => !a.leido).length : canasta.avisos_no_leidos;
  const historialOrdenado = [...(historial.datos ?? [])].sort((a, b) => b.fecha.localeCompare(a.fecha));
  const cadenasHistorial = [...new Set(historialOrdenado.flatMap((h) => h.por_cadena.map((p) => p.cadena_id ?? "")))].filter(Boolean);

  return (
    <div className="pila-grande">
      <Link to="/canastas" className="volver">← Mis canastas</Link>
      {toast && (
        <Vidrio className="toast" contentClassName="toast-contenido" role="status" elevated radius={16} bezel={16} refraction={90}>
          <span className="toast-icono" aria-hidden="true">✓</span>
          Canasta guardada. Copia su enlace para abrirla en otro dispositivo.
        </Vidrio>
      )}

      <header className="tarjeta pila">
        <form
          className="fila"
          onSubmit={(e) => {
            e.preventDefault();
            guardarNombre();
          }}
        >
          <input className="titulo-editable" aria-label="Nombre de la canasta" maxLength={80} value={nombre} onChange={(e) => setNombre(e.target.value)} onBlur={guardarNombre} />
        </form>
        {(recienCreada || !recordada) && (
          <p className="nota">
            🔒 <strong>Guarda este enlace:</strong> es la única forma de abrir la canasta desde otro dispositivo y no se puede recuperar.
          </p>
        )}
        <div className="fila enlace">
          <code className="enlace-texto">{enlace}</code>
          <button type="button" className="boton boton-secundario boton-chico" onClick={() => void copiar()}>
            {copiado ? "¡Copiado!" : "Copiar enlace"}
          </button>
        </div>
        {!recordada && (
          <div className="fila">
            {hayEspacio() ? (
              <button type="button" className="boton boton-secundario boton-chico" onClick={() => recordarCanasta({ id: canasta.id, nombre: canasta.nombre })}>
                Recordar en este navegador
              </button>
            ) : (
              <span className="texto-suave chico">Ya hay {MAX_CANASTAS} canastas en este navegador.</span>
            )}
          </div>
        )}
      </header>

      {errorAccion !== undefined && <MensajeError error={errorAccion} />}

      <div className="dos-columnas">
        <section className="tarjeta pila" aria-labelledby="t-productos">
          <div className="fila fila-separada">
            <h2 id="t-productos">Productos</h2>
            <Link to="/?modo=buscar" className="boton boton-secundario boton-chico">+ Agregar</Link>
          </div>
          {canasta.items.length === 0 ? (
            <Vacio titulo="La canasta está vacía">
              <Link to="/?modo=buscar">Busca productos</Link> y agrégalos.
            </Vacio>
          ) : (
            <ul className="items">
              {canasta.items.map((it) => (
                <li key={it.id} className="item">
                  <Link to={`/producto/${it.grupo_id}`} className="item-nombre">{it.nombre}</Link>
                  <div className="cantidad" aria-label={`Cantidad de ${it.nombre}`}>
                    <button type="button" className="boton-icono" aria-label="Uno menos" disabled={ocupado || it.cantidad <= 1}
                      onClick={() => void accion(() => api.cambiarCantidad(canasta.id, it.id, it.cantidad - 1))}>−</button>
                    <span aria-live="polite">{it.cantidad}</span>
                    <button type="button" className="boton-icono" aria-label="Uno más" disabled={ocupado || it.cantidad >= 99}
                      onClick={() => void accion(() => api.cambiarCantidad(canasta.id, it.id, it.cantidad + 1))}>+</button>
                  </div>
                  <button type="button" className="boton-texto" disabled={ocupado} onClick={() => void accion(() => api.quitarItem(canasta.id, it.id))}>
                    Quitar
                  </button>
                </li>
              ))}
            </ul>
          )}

          <fieldset className="cadenas">
            <legend>Cotizar en</legend>
            {cadenas.map((c) => (
              <label key={c.id} className="opcion">
                <input type="checkbox" checked={!canasta.excluir_cadenas.includes(c.id)} disabled={ocupado} onChange={() => alternarCadena(c.id)} />
                {c.nombre}
              </label>
            ))}
          </fieldset>
        </section>

        <section className="tarjeta pila" aria-labelledby="t-avisos">
          <div className="fila fila-separada">
            <h2 id="t-avisos">Avisos</h2>
            {noLeidos > 0 && <span className="contador">{noLeidos} sin leer</span>}
          </div>
          {avisos.cargando && !avisos.datos ? (
            <Cargando texto="Cargando avisos…" />
          ) : avisos.error ? (
            <MensajeError error={avisos.error} reintentar={avisos.recargar} />
          ) : (avisos.datos ?? []).length === 0 ? (
            <Vacio titulo="Sin avisos por ahora">Recotizamos tu canasta cada día y te avisamos aquí si cambia la tienda más barata.</Vacio>
          ) : (
            <ul className="avisos">
              {avisos.datos!.map((a) => (
                <li key={a.id} className={a.leido ? "aviso leido" : "aviso"}>
                  <div>
                    <span className="chico texto-suave">{fecha(a.fecha)}</span>
                    <p>{a.mensaje}</p>
                  </div>
                  <button type="button" className="boton-texto" onClick={() => void marcar(a)}>
                    {a.leido ? "Marcar no leído" : "Marcar leído"}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section aria-labelledby="t-cot" className="pila">
        <h2 id="t-cot">Cotización de hoy</h2>
        {canasta.items.length === 0 ? (
          <Vacio titulo="Agrega productos para ver la cotización" />
        ) : cot.cargando ? (
          <Cargando texto="Cotizando con los precios más recientes…" />
        ) : cot.error || !cot.datos ? (
          <MensajeError error={cot.error} reintentar={cot.recargar} />
        ) : (
          <ResultadoCotizacion cotizacion={cot.datos} />
        )}
      </section>

      <section className="tarjeta pila" aria-labelledby="t-hist">
        <h2 id="t-hist">Historial</h2>
        {historial.cargando ? (
          <Cargando texto="Cargando historial…" />
        ) : historial.error ? (
          <MensajeError error={historial.error} reintentar={historial.recargar} />
        ) : historialOrdenado.length === 0 ? (
          <Vacio titulo="Aún no hay historial">La primera recotización diaria aparecerá aquí.</Vacio>
        ) : (
          <>
            <GraficaLineas
              titulo="Total comparable de la canasta por cadena"
              series={cadenasHistorial.map((c) => ({
                nombre: nombreCadena(c),
                puntos: historialOrdenado.flatMap((h) => {
                  const t = h.por_cadena.find((p) => p.cadena_id === c)?.total_comparable;
                  return t == null ? [] : [{ x: h.fecha, y: t }];
                }),
              }))}
            />
            <div className="tabla-contenedor">
              <table className="tabla">
                <thead>
                  <tr>
                    <th scope="col">Fecha</th>
                    <th scope="col">Más barata</th>
                    {cadenasHistorial.map((c) => (
                      <th scope="col" key={c} className="num">{nombreCadena(c)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {historialOrdenado.map((h) => (
                    <tr key={h.fecha}>
                      <th scope="row">{fecha(h.fecha)}</th>
                      <td>{h.tienda_unica.cadena_id ? nombreCadena(h.tienda_unica.cadena_id) : "—"}</td>
                      {cadenasHistorial.map((c) => (
                        <td key={c} className="num">{q(h.por_cadena.find((p) => p.cadena_id === c)?.total_comparable)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section className="zona-peligro">
        <button type="button" className="boton boton-peligro" onClick={() => setConfirmarBorrar(true)}>
          Borrar canasta
        </button>
      </section>

      <Modal abierto={confirmarBorrar} titulo="¿Borrar la canasta?" alCerrar={() => setConfirmarBorrar(false)}>
        <div className="pila">
          <p>
            Se borrará <strong>{canasta.nombre}</strong> con su historial y avisos. Quien tenga el enlace tampoco podrá abrirla. No se puede deshacer.
          </p>
          <div className="fila">
            <button type="button" className="boton boton-peligro" disabled={ocupado} onClick={() => void borrar()}>
              {ocupado ? "Borrando…" : "Sí, borrar"}
            </button>
            <button type="button" className="boton boton-secundario" onClick={() => setConfirmarBorrar(false)}>
              Cancelar
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
