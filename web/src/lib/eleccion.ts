import type { GrupoResumen, ItemCotizado } from "../api";

/**
 * Arma la lista que se vuelve a cotizar cuando la persona elige una opción de un ambiguo.
 *
 * Se re-cotiza con `lista` (no con `items`) para que la API vuelva a buscar el equivalente más
 * barato de cada genérico en cada cadena. Con `items` quedaría amarrado al `grupo_id` de la
 * cadena ganadora y podría salir como faltante en la otra.
 *
 * Toma el `texto` de cada ítem en orden y cambia solo el del ambiguo elegido por el nombre de la
 * opción (con la cantidad delante si es mayor que 1). Los otros ambiguos conservan su texto y la
 * API los vuelve a devolver como ambiguos.
 */
export function listaConEleccion(items: ItemCotizado[], elegido: ItemCotizado, opcion: GrupoResumen): string {
  return [...items]
    .sort((a, b) => a.indice - b.indice)
    .map((i) => {
      if (i.indice !== elegido.indice) return i.texto;
      const cantidad = elegido.cantidad ?? 1;
      return cantidad > 1 ? `${cantidad} ${opcion.nombre}` : opcion.nombre;
    })
    .join(", ");
}
