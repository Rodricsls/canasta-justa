// Cliente en modo `ejemplos` (MODO_DATOS=ejemplos): responde con los JSON de
// contratos/ejemplos/ y simula en memoria las canastas, para demostrar toda la interfaz sin
// backend. Los totales de `items` se arman aquí SOLO porque no hay backend: en modo real
// todos los montos vienen de la API y el front no recalcula nada.
import { ApiError, mensajeDeError, type ClienteApi } from "./cliente";
import type {
  Aviso,
  Canasta,
  Cotizacion,
  GrupoResumen,
  ItemCotizado,
  ItemEntrada,
  PuntoHistorial,
  TotalCadena,
} from "./tipos";

import cadenasJson from "./ejemplos/cadenas.json";
import canastaJson from "./ejemplos/canasta.json";
import avisosJson from "./ejemplos/canasta_avisos.json";
import historialJson from "./ejemplos/canasta_historial.json";
import cotizacionJson from "./ejemplos/cotizacion.json";
import saludJson from "./ejemplos/health.json";
import imagenJson from "./ejemplos/imagen_identificar.json";
import imagenVaciaJson from "./ejemplos/imagen_sin_resultado.json";
import detalleJson from "./ejemplos/producto_detalle.json";
import buscarJson from "./ejemplos/productos_buscar.json";

const copia = <T>(x: T): T => structuredClone(x);
const redondear = (n: number) => Math.round(n * 100) / 100;

/** Catálogo de grupos conocido por los ejemplos, para resolver `items` y el detalle. */
function armarCatalogo(): Map<number, GrupoResumen> {
  const catalogo = new Map<number, GrupoResumen>();
  const agregar = (g: GrupoResumen) => {
    if (!catalogo.has(g.grupo_id)) catalogo.set(g.grupo_id, g);
  };
  (buscarJson as GrupoResumen[]).forEach(agregar);
  (imagenJson.candidatos as GrupoResumen[]).forEach(agregar);
  const cot = cotizacionJson as Cotizacion;
  for (const it of cot.items) {
    it.opciones?.forEach(agregar);
    if (it.estado === "resuelto" && it.grupo_id != null) {
      agregar({
        grupo_id: it.grupo_id,
        nombre: it.nombre ?? it.texto,
        categoria: "abarrotes",
        precios: (it.por_cadena ?? []).map((p) => ({
          cadena_id: p.cadena_id,
          producto_id: p.producto_id ?? 0,
          nombre_en_cadena: p.nombre_en_cadena ?? "",
          precio: p.precio ?? null,
          disponible: p.disponible,
          fecha: cot.fecha_precios,
        })),
      });
    }
  }
  return catalogo;
}

/** Cotiza `items` con los precios de los ejemplos (simulación del backend). */
function cotizarItems(items: ItemEntrada[], excluir: string[], catalogo: Map<number, GrupoResumen>): Cotizacion {
  const cadenas = (cadenasJson as { id: string }[]).map((c) => c.id).filter((c) => !excluir.includes(c));
  const cotItems: ItemCotizado[] = items.map((e, indice) => {
    const g = catalogo.get(e.grupo_id);
    if (!g) return { indice, texto: `Producto ${e.grupo_id}`, estado: "no_encontrado", cantidad: e.cantidad };
    return {
      indice,
      texto: g.nombre,
      estado: "resuelto",
      cantidad: e.cantidad,
      grupo_id: g.grupo_id,
      nombre: g.nombre,
      equivalente: false,
      presentacion_por_confirmar: null,
      opciones: [],
      por_cadena: cadenas.map((cadena_id) => {
        const p = g.precios.find((x) => x.cadena_id === cadena_id && x.disponible && x.precio != null);
        return p
          ? {
              cadena_id,
              disponible: true,
              producto_id: p.producto_id,
              nombre_en_cadena: p.nombre_en_cadena,
              precio: p.precio,
              subtotal: redondear((p.precio ?? 0) * e.cantidad),
            }
          : { cadena_id, disponible: false, producto_id: null, nombre_en_cadena: null, precio: null, subtotal: null };
      }),
    };
  });

  const resueltos = cotItems.filter((i) => i.estado === "resuelto");
  const enTodas = resueltos.filter((i) => i.por_cadena!.every((p) => p.disponible));
  const porCadena: TotalCadena[] = cadenas.map((cadena_id) => {
    const sub = (i: ItemCotizado) => i.por_cadena!.find((p) => p.cadena_id === cadena_id)?.subtotal ?? 0;
    return {
      cadena_id,
      total_comparable: redondear(enTodas.reduce((s, i) => s + sub(i), 0)),
      total_disponible: redondear(resueltos.reduce((s, i) => s + sub(i), 0)),
      faltantes: resueltos
        .filter((i) => !i.por_cadena!.find((p) => p.cadena_id === cadena_id)?.disponible)
        .map((i) => i.indice),
    };
  });
  const ordenados = [...porCadena].sort((a, b) => a.total_comparable - b.total_comparable);
  const barata = ordenados[0];
  const cara = ordenados[ordenados.length - 1];
  const ahorro = barata && cara ? redondear(cara.total_comparable - barata.total_comparable) : 0;
  const asignacion = enTodas.map((i) => {
    const mejor = [...i.por_cadena!].sort((a, b) => (a.subtotal ?? 0) - (b.subtotal ?? 0))[0];
    return { indice: i.indice, cadena_id: mejor.cadena_id, subtotal: mejor.subtotal ?? 0 };
  });
  const totalComb = redondear(asignacion.reduce((s, a) => s + a.subtotal, 0));

  return {
    fecha_precios: (cotizacionJson as Cotizacion).fecha_precios,
    modelo: null,
    items: cotItems,
    por_cadena: porCadena,
    tienda_unica: {
      cadena_id: barata?.cadena_id ?? "",
      total_comparable: barata?.total_comparable ?? 0,
      ahorro_vs_mas_cara: ahorro,
      ahorro_pct: cara && cara.total_comparable > 0 ? redondear((ahorro / cara.total_comparable) * 100) : 0,
    },
    combinacion: {
      total: totalComb,
      ahorro_adicional: redondear((barata?.total_comparable ?? 0) - totalComb),
      asignacion: asignacion.map(({ indice, cadena_id }) => ({ indice, cadena_id })),
    },
    pendientes: {
      ambiguos: [],
      no_encontrados: cotItems.filter((i) => i.estado === "no_encontrado").map((i) => i.indice),
    },
  };
}

/**
 * Cotiza una `lista` con el ejemplo del contrato. Si la lista ya trae el nombre de una opción de
 * un ambiguo (la pantalla lo pone ahí al elegir), ese ítem sale resuelto: así la demo sin backend
 * no vuelve a preguntar lo mismo. Los demás ítems conservan su estado.
 */
function cotizarLista(lista: string, catalogo: Map<number, GrupoResumen>): Cotizacion {
  const base = cotizacionJson as Cotizacion;
  const texto = lista.toLowerCase();
  const elegidos = new Map<number, GrupoResumen>();
  for (const it of base.items) {
    const opcion = it.estado === "ambiguo" ? it.opciones?.find((o) => texto.includes(o.nombre.toLowerCase())) : undefined;
    if (opcion) elegidos.set(it.indice, opcion);
  }
  if (elegidos.size === 0) return copia(base);

  const entrada: ItemEntrada[] = base.items.flatMap((it) => {
    const elegido = elegidos.get(it.indice);
    if (elegido) return [{ grupo_id: elegido.grupo_id, cantidad: it.cantidad ?? 1 }];
    return it.estado === "resuelto" && it.grupo_id != null ? [{ grupo_id: it.grupo_id, cantidad: it.cantidad ?? 1 }] : [];
  });
  const cot = cotizarItems(entrada, [], catalogo);
  const resto = base.items
    .filter((it) => it.estado !== "resuelto" && !elegidos.has(it.indice))
    .map((it, k) => ({ ...copia(it), indice: cot.items.length + k }));
  cot.items.push(...resto);
  cot.pendientes = {
    ambiguos: resto.filter((i) => i.estado === "ambiguo").map((i) => i.indice),
    no_encontrados: resto.filter((i) => i.estado === "no_encontrado").map((i) => i.indice),
  };
  return cot;
}

const CLAVE_MEMORIA = "canasta-justa:ejemplos";

export function crearClienteEjemplos(opciones: { demoraMs?: number; persistir?: boolean } = {}): ClienteApi {
  const demora = opciones.demoraMs ?? 350;
  const persistir = opciones.persistir ?? true;
  const catalogo = armarCatalogo();
  const canastas = new Map<string, Canasta>();
  const avisos = new Map<string, Aviso[]>();
  const ejemplo = canastaJson as Canasta;
  canastas.set(ejemplo.id, copia(ejemplo));
  avisos.set(ejemplo.id, copia(avisosJson as Aviso[]));
  let siguienteItem = 100;

  // Las canastas simuladas sobreviven a recargar la página (solo en modo ejemplos).
  if (persistir) {
    try {
      const guardado = JSON.parse(localStorage.getItem(CLAVE_MEMORIA) ?? "null");
      if (guardado) {
        canastas.clear();
        avisos.clear();
        for (const [k, v] of guardado.canastas) canastas.set(k, v);
        for (const [k, v] of guardado.avisos) avisos.set(k, v);
        siguienteItem = guardado.siguienteItem ?? siguienteItem;
      }
    } catch {
      /* datos corruptos: se empieza de cero */
    }
  }
  const guardar = () => {
    if (persistir)
      localStorage.setItem(CLAVE_MEMORIA, JSON.stringify({ canastas: [...canastas], avisos: [...avisos], siguienteItem }));
  };

  const esperar = <T>(valor: T): Promise<T> =>
    new Promise((ok) => setTimeout(() => ok(copia(valor)), demora));
  const fallar = (status: number, detail?: string): Promise<never> =>
    new Promise((_, no) => setTimeout(() => no(new ApiError(status, mensajeDeError(status, detail))), demora));

  const obtener = (id: string): Canasta => {
    const c = canastas.get(id);
    if (!c) throw new ApiError(404, mensajeDeError(404, "No existe una canasta con ese enlace."));
    return c;
  };
  const conCanasta = <T>(id: string, fn: (c: Canasta) => T): Promise<T> => {
    try {
      const r = fn(obtener(id));
      guardar();
      return esperar(r);
    } catch (e) {
      return Promise.reject(e);
    }
  };
  const contarNoLeidos = (id: string, c: Canasta) => {
    c.avisos_no_leidos = (avisos.get(id) ?? []).filter((a) => !a.leido).length;
  };

  return {
    salud: () => esperar(saludJson as never),
    cadenas: () => esperar(cadenasJson),
    buscar: (q) => {
      const t = q.trim().toLowerCase();
      const todos = [...catalogo.values()];
      const hallados = todos.filter((g) => g.nombre.toLowerCase().includes(t) || (g.marca ?? "").toLowerCase().includes(t));
      return esperar(hallados.length ? hallados : t.length >= 2 ? [] : todos);
    },
    producto: (grupoId) => {
      const g = catalogo.get(grupoId);
      if (!g) return fallar(404, "No existe ese producto.");
      if (grupoId === detalleJson.grupo_id) return esperar(detalleJson as never);
      return esperar({ ...g, historial: [] });
    },
    identificarFoto: (foto) =>
      // Para probar el caso vacío en la demo: una foto cuyo nombre contenga "nada".
      esperar((foto.name.toLowerCase().includes("nada") ? imagenVaciaJson : imagenJson) as never),
    cotizar: (s) => {
      // Atajos para ver los estados de error sin backend: escribe #422, #429 o #503 en la lista.
      const codigo = s.lista?.match(/#(422|429|503)/)?.[1];
      if (codigo) {
        const detalles: Record<string, string> = { "422": "La lista está vacía o es demasiado larga." };
        return fallar(Number(codigo), detalles[codigo]);
      }
      if (s.items) return esperar(cotizarItems(s.items, s.excluir_cadenas ?? [], catalogo));
      return esperar(cotizarLista(s.lista ?? "", catalogo));
    },
    crearCanasta: (nueva) => {
      const id = crypto.randomUUID();
      const c: Canasta = {
        id,
        nombre: nueva.nombre,
        excluir_cadenas: nueva.excluir_cadenas ?? [],
        items: (nueva.items ?? []).map((e) => ({
          id: siguienteItem++,
          grupo_id: e.grupo_id,
          nombre: catalogo.get(e.grupo_id)?.nombre ?? `Producto ${e.grupo_id}`,
          cantidad: e.cantidad,
        })),
        avisos_no_leidos: 0,
        creada_en: new Date().toISOString(),
      };
      canastas.set(id, c);
      avisos.set(id, []);
      guardar();
      return esperar(c);
    },
    canasta: (id) => conCanasta(id, (c) => c),
    cambiarCanasta: (id, cambios) =>
      conCanasta(id, (c) => {
        if (cambios.nombre !== undefined) c.nombre = cambios.nombre;
        if (cambios.excluir_cadenas !== undefined) c.excluir_cadenas = [...cambios.excluir_cadenas];
        return c;
      }),
    borrarCanasta: (id) =>
      conCanasta(id, () => {
        canastas.delete(id);
        avisos.delete(id);
        return undefined;
      }),
    agregarItem: (id, item) =>
      conCanasta(id, (c) => {
        const ya = c.items.find((i) => i.grupo_id === item.grupo_id);
        if (ya) ya.cantidad = Math.min(99, ya.cantidad + item.cantidad);
        else
          c.items.push({
            id: siguienteItem++,
            grupo_id: item.grupo_id,
            nombre: catalogo.get(item.grupo_id)?.nombre ?? `Producto ${item.grupo_id}`,
            cantidad: item.cantidad,
          });
        return c;
      }),
    cambiarCantidad: (id, itemId, cantidad) =>
      conCanasta(id, (c) => {
        const it = c.items.find((i) => i.id === itemId);
        if (!it) throw new ApiError(404, mensajeDeError(404, "Ese producto ya no está en la canasta."));
        it.cantidad = cantidad;
        return c;
      }),
    quitarItem: (id, itemId) =>
      conCanasta(id, (c) => {
        c.items = c.items.filter((i) => i.id !== itemId);
        return c;
      }),
    cotizacionCanasta: (id) =>
      conCanasta(id, (c) =>
        cotizarItems(
          c.items.map((i) => ({ grupo_id: i.grupo_id, cantidad: i.cantidad })),
          c.excluir_cadenas,
          catalogo,
        ),
      ),
    historialCanasta: (id) => conCanasta(id, () => historialJson as PuntoHistorial[]),
    avisos: (id) => conCanasta(id, () => avisos.get(id) ?? []),
    marcarAviso: (id, avisoId, leido) =>
      conCanasta(id, (c) => {
        const a = (avisos.get(id) ?? []).find((x) => x.id === avisoId);
        if (!a) throw new ApiError(404, mensajeDeError(404, "Ese aviso no existe."));
        a.leido = leido;
        contarNoLeidos(id, c);
        return a;
      }),
  };
}
