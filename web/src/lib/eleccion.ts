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
  return listaConElecciones(items, [{ item: elegido, opcion }]);
}

export interface Eleccion {
  item: ItemCotizado;
  opcion: GrupoResumen;
}

/**
 * Varias elecciones a la vez (una por ambiguo): una sola recotización. La API toma el nombre
 * exacto de la opción como ese producto, así que lo elegido no vuelve a quedar ambiguo.
 */
export function listaConElecciones(items: ItemCotizado[], elecciones: Eleccion[]): string {
  const porIndice = new Map(elecciones.map((e) => [e.item.indice, e]));
  return [...items]
    .sort((a, b) => a.indice - b.indice)
    .map((i) => {
      const e = porIndice.get(i.indice);
      if (!e) return i.texto;
      const cantidad = e.item.cantidad ?? 1;
      return cantidad > 1 ? `${cantidad} ${e.opcion.nombre}` : e.opcion.nombre;
    })
    .join(", ");
}
