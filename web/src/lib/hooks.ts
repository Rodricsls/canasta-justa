import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { api, type Cadena } from "../api";
import { alCambiarCanastas, leerCanastas, type CanastaRecordada } from "./canastasGuardadas";

export interface Carga<T> {
  datos: T | undefined;
  error: Error | undefined;
  cargando: boolean;
  recargar: () => void;
  setDatos: (d: T) => void;
}

/** Carga datos de la API con estados de carga y error; `deps` vuelve a pedir. */
export function useCarga<T>(pedir: () => Promise<T>, deps: unknown[]): Carga<T> {
  const [datos, setDatos] = useState<T>();
  const [error, setError] = useState<Error>();
  const [cargando, setCargando] = useState(true);
  const [vuelta, setVuelta] = useState(0);
  const pedirRef = useRef(pedir);
  pedirRef.current = pedir;

  useEffect(() => {
    let vigente = true;
    setCargando(true);
    setError(undefined);
    pedirRef
      .current()
      .then((d) => vigente && setDatos(d))
      .catch((e: Error) => vigente && setError(e))
      .finally(() => vigente && setCargando(false));
    return () => {
      vigente = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, vuelta]);

  const recargar = useCallback(() => setVuelta((v) => v + 1), []);
  return { datos, error, cargando, recargar, setDatos };
}

let cadenasCache: Promise<Cadena[]> | undefined;

/** Nombre legible de cada cadena ("latorre" → "La Torre"), pedido una sola vez. */
export function useCadenas(): { cadenas: Cadena[]; nombre: (id: string) => string } {
  const [cadenas, setCadenas] = useState<Cadena[]>([]);
  useEffect(() => {
    cadenasCache ??= api.cadenas().catch((e) => {
      cadenasCache = undefined;
      throw e;
    });
    let vigente = true;
    cadenasCache.then((c) => vigente && setCadenas(c)).catch(() => {});
    return () => {
      vigente = false;
    };
  }, []);
  const nombre = useCallback(
    (id: string) => cadenas.find((c) => c.id === id)?.nombre ?? id,
    [cadenas],
  );
  return { cadenas, nombre };
}

let instantanea = leerCanastas();
let instantaneaJson = JSON.stringify(instantanea);
function suscribir(fn: () => void) {
  return alCambiarCanastas(() => {
    const nueva = leerCanastas();
    const json = JSON.stringify(nueva);
    if (json !== instantaneaJson) {
      instantanea = nueva;
      instantaneaJson = json;
    }
    fn();
  });
}

/** Lista reactiva de las canastas recordadas en este navegador. */
export function useCanastasGuardadas(): CanastaRecordada[] {
  return useSyncExternalStore(suscribir, () => instantanea);
}
