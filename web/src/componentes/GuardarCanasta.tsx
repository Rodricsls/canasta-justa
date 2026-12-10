import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type ItemEntrada } from "../api";
import { MAX_CANASTAS, recordarCanasta } from "../lib/canastasGuardadas";
import { useCanastasGuardadas } from "../lib/hooks";
import { MensajeError } from "./Estados";
import { Modal } from "./Modal";
import { BotonVidrio } from "./Vidrio";

/** "Guardar como canasta" desde una cotización: crea la canasta con los productos resueltos. */
export function GuardarCanasta({ items, excluir = [] }: { items: ItemEntrada[]; excluir?: string[] }) {
  const guardadas = useCanastasGuardadas();
  const navegar = useNavigate();
  const [abierto, setAbierto] = useState(false);
  const [nombre, setNombre] = useState("Compra de la semana");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<unknown>();
  const lleno = guardadas.length >= MAX_CANASTAS;

  const guardar = async () => {
    setEnviando(true);
    setError(undefined);
    try {
      const c = await api.crearCanasta({ nombre: nombre.trim() || "Mi canasta", items, excluir_cadenas: excluir });
      recordarCanasta({ id: c.id, nombre: c.nombre });
      setAbierto(false);
      navegar(`/canasta/${c.id}`, { state: { recienCreada: true } });
    } catch (e) {
      setError(e);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <>
      <BotonVidrio type="button" disabled={items.length === 0} onClick={() => setAbierto(true)}>
        Guardar como canasta
      </BotonVidrio>
      <Modal abierto={abierto} titulo="Guardar como canasta" alCerrar={() => setAbierto(false)}>
        {lleno ? (
          <p>
            Ya tienes {MAX_CANASTAS} canastas en este navegador. Borra una en <strong>Mis canastas</strong> para guardar otra.
          </p>
        ) : (
          <form
            className="pila"
            onSubmit={(e) => {
              e.preventDefault();
              void guardar();
            }}
          >
            <p className="texto-suave">
              Guardaremos {items.length} producto{items.length === 1 ? "" : "s"} y la recotizaremos cada día. Te avisamos si cambia la tienda más barata.
            </p>
            <label className="campo">
              Nombre
              <input autoFocus required maxLength={80} value={nombre} onChange={(e) => setNombre(e.target.value)} />
            </label>
            {error !== undefined && <MensajeError error={error} />}
            <button type="submit" className="boton" disabled={enviando}>
              {enviando ? "Guardando…" : "Guardar"}
            </button>
          </form>
        )}
      </Modal>
    </>
  );
}
