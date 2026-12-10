import type { ReactNode } from "react";
import { ApiError } from "../api";

export function Cargando({ texto = "Cargando…" }: { texto?: string }) {
  return (
    <div className="estado estado-carga" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      {texto}
    </div>
  );
}

/** Silueta del resultado mientras se cotiza (~3 s): la pantalla no salta al llegar los datos. */
export function EsqueletoResultado() {
  return (
    <div className="esqueleto" aria-hidden="true">
      <div className="esqueleto-bloque esqueleto-hero" />
      <div className="esqueleto-fila">
        <div className="esqueleto-bloque" />
        <div className="esqueleto-bloque" />
      </div>
    </div>
  );
}

export function Vacio({ titulo, children }: { titulo: string; children?: ReactNode }) {
  return (
    <div className="estado estado-vacio">
      <strong>{titulo}</strong>
      {children && <div>{children}</div>}
    </div>
  );
}

export function MensajeError({ error, reintentar }: { error: unknown; reintentar?: () => void }) {
  const status = error instanceof ApiError ? error.status : undefined;
  const mensaje = error instanceof Error ? error.message : "Algo salió mal.";
  const titulo =
    status === 404 ? "No encontrado" : status === 429 ? "Un momento" : status === 503 ? "IA no disponible" : "No se pudo completar";
  return (
    <div className="estado estado-error" role="alert">
      <strong>{titulo}</strong>
      <div>{mensaje}</div>
      {reintentar && status !== 404 && (
        <button type="button" className="boton boton-secundario" onClick={reintentar}>
          Intentar de nuevo
        </button>
      )}
    </div>
  );
}
