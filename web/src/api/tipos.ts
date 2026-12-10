// Tipos del contrato (contratos/openapi.yaml v1.1). Escritos a mano: si el contrato cambia,
// se actualizan aquí y se corre `npm run contrato` para copiar los ejemplos nuevos.

export type Categoria = "abarrotes" | "limpieza" | "cuidado_personal";

export interface ErrorApi {
  detail: string;
}

export interface Salud {
  estado: "ok" | "degradado";
  motivo?: string;
  dependencias: Record<string, boolean>;
}

export interface Cadena {
  id: string;
  nombre: string;
  grupo_empresarial: string;
}

export interface PrecioCadena {
  cadena_id: string;
  producto_id: number;
  nombre_en_cadena: string;
  precio: number | null;
  precio_regular?: number | null;
  precio_unitario?: number | null;
  unidad_referencia?: string | null;
  disponible: boolean;
  url?: string | null;
  fecha?: string;
}

export interface GrupoResumen {
  grupo_id: number;
  nombre: string;
  marca?: string | null;
  categoria: Categoria;
  presentacion?: string | null;
  imagen_url?: string | null;
  precios: PrecioCadena[];
}

export interface PuntoPrecio {
  cadena_id: string;
  fecha: string;
  precio: number;
  precio_regular?: number | null;
}

export interface GrupoDetalle extends GrupoResumen {
  historial: PuntoPrecio[];
}

export interface Candidato extends GrupoResumen {
  confianza?: number;
}

export interface ResultadoImagen {
  descripcion: string;
  candidatos: Candidato[];
}

export interface ItemEntrada {
  grupo_id: number;
  cantidad: number;
}

export interface SolicitudCotizacion {
  lista?: string;
  items?: ItemEntrada[];
  excluir_cadenas?: string[];
  modelo?: string;
}

export interface ItemPorCadena {
  cadena_id: string;
  disponible: boolean;
  producto_id?: number | null;
  nombre_en_cadena?: string | null;
  precio?: number | null;
  subtotal?: number | null;
}

export type EstadoItem = "resuelto" | "ambiguo" | "no_encontrado";

export interface ItemCotizado {
  indice: number;
  texto: string;
  estado: EstadoItem;
  cantidad?: number;
  grupo_id?: number | null;
  nombre?: string | null;
  equivalente?: boolean;
  presentacion_por_confirmar?: string | null;
  opciones?: GrupoResumen[];
  por_cadena?: ItemPorCadena[];
}

export interface TotalCadena {
  cadena_id: string;
  total_comparable: number;
  total_disponible: number;
  faltantes: number[];
}

export interface Cotizacion {
  fecha_precios: string;
  modelo?: string | null;
  uso?: {
    tokens_entrada?: number;
    tokens_salida?: number;
    costo_usd?: number;
    segundos_ia?: number;
  } | null;
  items: ItemCotizado[];
  por_cadena: TotalCadena[];
  tienda_unica: {
    cadena_id: string;
    total_comparable: number;
    ahorro_vs_mas_cara: number;
    ahorro_pct?: number;
  };
  combinacion: {
    total: number;
    ahorro_adicional: number;
    asignacion: { indice: number; cadena_id: string }[];
  };
  pendientes: { ambiguos: number[]; no_encontrados: number[] };
}

export interface CanastaNueva {
  nombre: string;
  items?: ItemEntrada[];
  excluir_cadenas?: string[];
}

export interface CanastaCambios {
  nombre?: string;
  excluir_cadenas?: string[];
}

export interface ItemCanasta {
  id: number;
  grupo_id: number;
  nombre: string;
  cantidad: number;
}

export interface Canasta {
  id: string;
  nombre: string;
  excluir_cadenas: string[];
  items: ItemCanasta[];
  avisos_no_leidos: number;
  creada_en?: string;
}

export interface PuntoHistorial {
  fecha: string;
  tienda_unica: { cadena_id?: string; total_comparable?: number };
  por_cadena: { cadena_id?: string; total_comparable?: number }[];
}

export type TipoAviso = "cambio_tienda" | "variacion_total" | "no_disponible";

export interface Aviso {
  id: number;
  fecha: string;
  tipo: TipoAviso;
  mensaje: string;
  datos?: Record<string, unknown>;
  leido: boolean;
}
