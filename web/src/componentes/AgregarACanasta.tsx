import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { MAX_CANASTAS, recordarCanasta } from "../lib/canastasGuardadas";
import { useCanastasGuardadas } from "../lib/hooks";
import { MensajeError } from "./Estados";
import { Modal } from "./Modal";

/** Botón "Agregar a canasta": elige una canasta guardada o crea una nueva con el producto. */
export function AgregarACanasta({ grupoId, nombre, compacto = false }: { grupoId: number; nombre: string; compacto?: boolean }) {
  const guardadas = useCanastasGuardadas();
  const [abierto, setAbierto] = useState(false);
  const [cantidad, setCantidad] = useState(1);
  const [destino, setDestino] = useState<string>("");
  const [nuevaNombre, setNuevaNombre] = useState("Mi canasta");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<unknown>();
  const [listo, setListo] = useState<{ id: string; nombre: string }>();

  const abrir = () => {
    setDestino(guardadas[0]?.id ?? "nueva");
    setCantidad(1);
    setError(undefined);
    setListo(undefined);
    setAbierto(true);
  };

  const confirmar = async () => {
    setEnviando(true);
    setError(undefined);
    try {
      if (destino === "nueva") {
        if (guardadas.length >= MAX_CANASTAS) throw new Error(`Ya tienes ${MAX_CANASTAS} canastas en este navegador. Borra una para crear otra.`);
        const c = await api.crearCanasta({ nombre: nuevaNombre.trim() || "Mi canasta", items: [{ grupo_id: grupoId, cantidad }] });
        recordarCanasta({ id: c.id, nombre: c.nombre });
        setListo({ id: c.id, nombre: c.nombre });
      } else {
        const c = await api.agregarItem(destino, { grupo_id: grupoId, cantidad });
        recordarCanasta({ id: c.id, nombre: c.nombre });
        setListo({ id: c.id, nombre: c.nombre });
      }
    } catch (e) {
      setError(e);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <>
      <button type="button" className={compacto ? "boton boton-secundario boton-chico" : "boton boton-secundario"} onClick={abrir}>
        + Agregar a canasta
      </button>
      <Modal abierto={abierto} titulo="Agregar a canasta" alCerrar={() => setAbierto(false)}>
        {listo ? (
          <div className="pila">
            <p>
              Listo: agregamos <strong>{nombre}</strong> a <strong>{listo.nombre}</strong>.
            </p>
            <div className="fila">
              <Link className="boton" to={`/canasta/${listo.id}`} onClick={() => setAbierto(false)}>
                Ver canasta
              </Link>
              <button type="button" className="boton boton-secundario" onClick={() => setAbierto(false)}>
                Seguir comprando
              </button>
            </div>
          </div>
        ) : (
          <form
            className="pila"
            onSubmit={(e) => {
              e.preventDefault();
              void confirmar();
            }}
          >
            <p className="texto-suave">{nombre}</p>
            <label className="campo">
              Cantidad
              <input type="number" min={1} max={99} value={cantidad} onChange={(e) => setCantidad(Math.max(1, Math.min(99, Number(e.target.value) || 1)))} />
            </label>
            <fieldset className="campo">
              <legend>¿En qué canasta?</legend>
              {guardadas.map((c) => (
                <label key={c.id} className="opcion">
                  <input type="radio" name="destino" value={c.id} checked={destino === c.id} onChange={() => setDestino(c.id)} />
                  {c.nombre || "Canasta sin nombre"}
                </label>
              ))}
              <label className="opcion">
                <input
                  type="radio"
                  name="destino"
                  value="nueva"
                  checked={destino === "nueva"}
                  disabled={guardadas.length >= MAX_CANASTAS}
                  onChange={() => setDestino("nueva")}
                />
                Nueva canasta {guardadas.length >= MAX_CANASTAS && `(máximo ${MAX_CANASTAS})`}
              </label>
              {destino === "nueva" && (
                <input aria-label="Nombre de la nueva canasta" maxLength={80} value={nuevaNombre} onChange={(e) => setNuevaNombre(e.target.value)} />
              )}
            </fieldset>
            {error !== undefined && <MensajeError error={error} />}
            <button type="submit" className="boton" disabled={enviando}>
              {enviando ? "Agregando…" : "Agregar"}
            </button>
          </form>
        )}
      </Modal>
    </>
  );
}
