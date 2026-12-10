// Interfaz única del cliente de la API. Las pantallas solo conocen esto; el modo
// (`real` o `ejemplos`) se elige con MODO_DATOS en config.js.
import type {
  Aviso,
  Cadena,
  Canasta,
  CanastaCambios,
  CanastaNueva,
  Cotizacion,
  GrupoDetalle,
  GrupoResumen,
  ItemEntrada,
  PuntoHistorial,
  ResultadoImagen,
  Salud,
  SolicitudCotizacion,
} from "./tipos";

export interface ClienteApi {
  salud(): Promise<Salud>;
  cadenas(): Promise<Cadena[]>;
  buscar(q: string, limite?: number): Promise<GrupoResumen[]>;
  producto(grupoId: number): Promise<GrupoDetalle>;
  identificarFoto(foto: File): Promise<ResultadoImagen>;
  cotizar(solicitud: SolicitudCotizacion): Promise<Cotizacion>;
  crearCanasta(nueva: CanastaNueva): Promise<Canasta>;
  canasta(id: string): Promise<Canasta>;
  cambiarCanasta(id: string, cambios: CanastaCambios): Promise<Canasta>;
  borrarCanasta(id: string): Promise<void>;
  agregarItem(id: string, item: ItemEntrada): Promise<Canasta>;
  cambiarCantidad(id: string, itemId: number, cantidad: number): Promise<Canasta>;
  quitarItem(id: string, itemId: number): Promise<Canasta>;
  cotizacionCanasta(id: string): Promise<Cotizacion>;
  historialCanasta(id: string): Promise<PuntoHistorial[]>;
  avisos(id: string): Promise<Aviso[]>;
  marcarAviso(id: string, avisoId: number, leido: boolean): Promise<Aviso>;
}

/** Error de la API con el código HTTP (0 = sin conexión) y un mensaje para la persona. */
export class ApiError extends Error {
  readonly status: number;
  constructor(status: number, mensaje: string) {
    super(mensaje);
    this.name = "ApiError";
    this.status = status;
  }
}

/** Mensaje claro para cada código de error del contrato. */
export function mensajeDeError(status: number, detail?: string): string {
  switch (status) {
    case 0:
      return "No pudimos conectar con el servidor. Revisa tu conexión e intenta de nuevo.";
    case 404:
      return detail || "No encontramos lo que buscas.";
    case 422:
      return detail || "Revisa los datos e intenta de nuevo.";
    case 429:
      return "Hiciste muchas consultas seguidas. Espera un minuto y vuelve a intentar.";
    case 503:
      return "El servicio de IA no respondió a tiempo. Intenta de nuevo en unos segundos.";
    default:
      return detail || "Algo salió mal en el servidor. Intenta de nuevo.";
  }
}
