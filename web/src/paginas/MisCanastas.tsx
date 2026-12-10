import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError, type Canasta } from "../api";
import { Cargando, Vacio } from "../componentes/Estados";
import { idDesdeEnlace, MAX_CANASTAS, olvidarCanasta } from "../lib/canastasGuardadas";
import { useCanastasGuardadas, useCarga } from "../lib/hooks";

type Fila = { id: string; nombre: string; canasta?: Canasta; error?: unknown };

export function MisCanastas() {
  const guardadas = useCanastasGuardadas();
  const navegar = useNavigate();
  const [enlace, setEnlace] = useState("");
  const [errorEnlace, setErrorEnlace] = useState("");
  const ids = guardadas.map((g) => g.id).join(",");
  const { datos: filas, cargando } = useCarga<Fila[]>(
    () =>
      Promise.all(
        guardadas.map((g) =>
          api.canasta(g.id).then(
            (canasta) => ({ ...g, canasta }),
            (error) => ({ ...g, error }),
          ),
        ),
      ),
    [ids],
  );

  const abrir = () => {
    const id = idDesdeEnlace(enlace);
    if (!id) {
      setErrorEnlace("Pega el enlace completo de la canasta (…/canasta/xxxxxxxx-xxxx-…).");
      return;
    }
    navegar(`/canasta/${id}`);
  };

  return (
    <div className="pila-grande">
      <header className="fila fila-separada">
        <h1>Mis canastas</h1>
        <span className="texto-suave chico">
          {guardadas.length}/{MAX_CANASTAS} en este navegador
        </span>
      </header>
      <p className="nota">
        🔒 Tus canastas no tienen usuario ni contraseña: <strong>el enlace es la llave</strong>. Este navegador recuerda hasta {MAX_CANASTAS}; si borras sus datos o cambias de
        teléfono, solo podrás abrirlas con el enlace. Guárdalo.
      </p>

      {guardadas.length === 0 ? (
        <Vacio titulo="Todavía no tienes canastas">
          Cotiza una lista y pulsa <strong>Guardar como canasta</strong>, o agrega productos desde la búsqueda.{" "}
          <Link to="/">Empezar</Link>
        </Vacio>
      ) : cargando && !filas ? (
        <Cargando texto="Cargando tus canastas…" />
      ) : (
        <ul className="lista-canastas">
          {(filas ?? guardadas.map((g) => ({ ...g }) as Fila)).map((f) => {
            const noExiste = f.error instanceof ApiError && f.error.status === 404;
            return (
              <li key={f.id} className="tarjeta canasta-fila">
                {f.canasta ? (
                  <Link to={`/canasta/${f.id}`} className="canasta-enlace">
                    <strong>{f.canasta.nombre}</strong>
                    <span className="texto-suave chico">
                      {f.canasta.items.length} producto{f.canasta.items.length === 1 ? "" : "s"}
                    </span>
                  </Link>
                ) : (
                  <div className="canasta-enlace">
                    <strong>{f.nombre || "Canasta"}</strong>
                    <span className="falta chico">{noExiste ? "Esta canasta ya no existe." : "No pudimos cargarla ahora."}</span>
                  </div>
                )}
                {f.canasta && f.canasta.avisos_no_leidos > 0 && (
                  <span className="contador" title="Avisos sin leer">
                    {f.canasta.avisos_no_leidos}
                  </span>
                )}
                {noExiste && (
                  <button type="button" className="boton boton-secundario boton-chico" onClick={() => olvidarCanasta(f.id)}>
                    Quitar de la lista
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}

      <form
        className="tarjeta pila"
        onSubmit={(e) => {
          e.preventDefault();
          abrir();
        }}
      >
        <label htmlFor="enlace" className="etiqueta-campo">
          ¿Tienes el enlace de una canasta?
        </label>
        <div className="fila">
          <input id="enlace" placeholder="Pega aquí el enlace" value={enlace} onChange={(e) => { setEnlace(e.target.value); setErrorEnlace(""); }} />
          <button type="submit" className="boton boton-secundario">Abrir</button>
        </div>
        {errorEnlace && <p className="falta chico" role="alert">{errorEnlace}</p>}
      </form>
    </div>
  );
}
