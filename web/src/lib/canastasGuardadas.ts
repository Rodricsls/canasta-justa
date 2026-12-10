// Canastas recordadas por este navegador: solo sus ids (el id es el enlace privado).
// Máximo 10 por navegador (ronda 1b, flujo 8): el front lo impide.
export const MAX_CANASTAS = 10;
const CLAVE = "canasta-justa:canastas";
const EVENTO = "canastas-guardadas";

export interface CanastaRecordada {
  id: string;
  nombre: string;
}

export function leerCanastas(): CanastaRecordada[] {
  try {
    const crudo = JSON.parse(localStorage.getItem(CLAVE) ?? "[]");
    return Array.isArray(crudo)
      ? crudo.filter((c) => c && typeof c.id === "string").map((c) => ({ id: c.id, nombre: String(c.nombre ?? "") }))
      : [];
  } catch {
    return [];
  }
}

function escribir(lista: CanastaRecordada[]) {
  localStorage.setItem(CLAVE, JSON.stringify(lista));
  window.dispatchEvent(new Event(EVENTO));
}

export function hayEspacio(): boolean {
  return leerCanastas().length < MAX_CANASTAS;
}

/** Recuerda (o renombra) una canasta. Devuelve false si ya hay 10 y es nueva. */
export function recordarCanasta(c: CanastaRecordada): boolean {
  const lista = leerCanastas();
  const i = lista.findIndex((x) => x.id === c.id);
  if (i >= 0) {
    lista[i] = c;
  } else {
    if (lista.length >= MAX_CANASTAS) return false;
    lista.unshift(c);
  }
  escribir(lista);
  return true;
}

export function olvidarCanasta(id: string) {
  escribir(leerCanastas().filter((c) => c.id !== id));
}

export function estaRecordada(id: string): boolean {
  return leerCanastas().some((c) => c.id === id);
}

/** Suscripción a cambios (misma pestaña y otras pestañas). */
export function alCambiarCanastas(fn: () => void): () => void {
  const enStorage = (e: StorageEvent) => e.key === CLAVE && fn();
  window.addEventListener(EVENTO, fn);
  window.addEventListener("storage", enStorage);
  return () => {
    window.removeEventListener(EVENTO, fn);
    window.removeEventListener("storage", enStorage);
  };
}

const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;

/** Saca el id de un enlace pegado (".../canasta/<uuid>") o de un uuid suelto. */
export function idDesdeEnlace(texto: string): string | null {
  return texto.match(UUID)?.[0].toLowerCase() ?? null;
}
