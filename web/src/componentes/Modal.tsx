import { useEffect, useRef, type ReactNode } from "react";
import { Vidrio } from "./Vidrio";

/** Diálogo nativo (<dialog>): accesible, cierra con Esc y al hacer clic fuera. */
export function Modal({ abierto, titulo, alCerrar, children }: { abierto: boolean; titulo: string; alCerrar: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (abierto && !d.open) d.showModal?.();
    if (!abierto && d.open) d.close?.();
  }, [abierto]);
  return (
    <dialog
      ref={ref}
      className="modal"
      aria-label={titulo}
      onClose={alCerrar}
      onClick={(e) => e.target === ref.current && alCerrar()}
    >
      {abierto && (
        <Vidrio elevated radius={20} bezel={24} refraction={120} frost={0.55} contentClassName="modal-cuerpo">
          <header className="modal-cabecera">
            <h2>{titulo}</h2>
            <button type="button" className="boton-icono" onClick={alCerrar} aria-label="Cerrar">
              ×
            </button>
          </header>
          {children}
        </Vidrio>
      )}
    </dialog>
  );
}
