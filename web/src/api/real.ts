// Cliente contra la API real (FastAPI). La URL base llega en config.js.
import { ApiError, mensajeDeError, type ClienteApi } from "./cliente";

type Fetch = typeof fetch;

export function crearClienteReal(baseUrl: string, fetcher: Fetch = (...a) => fetch(...a)): ClienteApi {
  const base = baseUrl.replace(/\/+$/, "");

  async function pedir<T>(ruta: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
    headers.set("Accept", "application/json");
    let resp: Response;
    try {
      resp = await fetcher(base + ruta, { ...init, headers });
    } catch {
      throw new ApiError(0, mensajeDeError(0));
    }
    if (resp.status === 204) return undefined as T;
    let cuerpo: unknown = null;
    try {
      cuerpo = await resp.json();
    } catch {
      cuerpo = null;
    }
    if (!resp.ok) {
      const detail =
        cuerpo && typeof (cuerpo as { detail?: unknown }).detail === "string"
          ? (cuerpo as { detail: string }).detail
          : undefined;
      throw new ApiError(resp.status, mensajeDeError(resp.status, detail));
    }
    return cuerpo as T;
  }

  const json = (metodo: string, datos: unknown): RequestInit => ({ method: metodo, body: JSON.stringify(datos) });
  const c = (id: string) => `/canastas/${encodeURIComponent(id)}`;

  return {
    salud: () => pedir("/health"),
    cadenas: () => pedir("/cadenas"),
    buscar: (q, limite = 10) =>
      pedir(`/productos/buscar?${new URLSearchParams({ q, limite: String(limite) })}`),
    producto: (grupoId) => pedir(`/productos/${grupoId}`),
    identificarFoto: (foto) => {
      const datos = new FormData();
      datos.append("foto", foto);
      return pedir("/imagen/identificar", { method: "POST", body: datos });
    },
    cotizar: (solicitud) => pedir("/cotizaciones", json("POST", solicitud)),
    crearCanasta: (nueva) => pedir("/canastas", json("POST", nueva)),
    canasta: (id) => pedir(c(id)),
    cambiarCanasta: (id, cambios) => pedir(c(id), json("PATCH", cambios)),
    borrarCanasta: (id) => pedir(c(id), { method: "DELETE" }),
    agregarItem: (id, item) => pedir(`${c(id)}/items`, json("POST", item)),
    cambiarCantidad: (id, itemId, cantidad) => pedir(`${c(id)}/items/${itemId}`, json("PATCH", { cantidad })),
    quitarItem: (id, itemId) => pedir(`${c(id)}/items/${itemId}`, { method: "DELETE" }),
    cotizacionCanasta: (id) => pedir(`${c(id)}/cotizacion`),
    historialCanasta: (id) => pedir(`${c(id)}/historial`),
    avisos: (id) => pedir(`${c(id)}/avisos`),
    marcarAviso: (id, avisoId, leido) => pedir(`${c(id)}/avisos/${avisoId}`, json("PATCH", { leido })),
  };
}
