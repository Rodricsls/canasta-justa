import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { ApiError, type Cotizacion, type ItemCotizado } from "../api";
import cotizacion from "../api/ejemplos/cotizacion.json";
import { crearClienteEjemplos } from "../api/ejemplos";
import { listaConEleccion, listaConElecciones, nombreConPresentacion } from "../lib/eleccion";
import { Inicio } from "../paginas/Inicio";

const cotizar = vi.fn();
vi.mock("../api", async (original) => {
  const real = await original<typeof import("../api")>();
  return {
    ...real,
    api: {
      cotizar: (...a: unknown[]) => cotizar(...a),
      cadenas: () => Promise.resolve([{ id: "walmart", nombre: "Walmart" }, { id: "latorre", nombre: "La Torre" }]),
    },
  };
});

const cot = cotizacion as Cotizacion;
const aceite = cot.items.find((i) => i.texto === "aceite")!;
const palma = aceite.opciones!.find((o) => o.grupo_id === 311)!;
const LISTA_ELEGIDA = "2 litros de leche La Vaquita, arroz de libra, papel higiénico, Aceite de palma Real 750 ml, velas aromáticas";

describe("listaConEleccion", () => {
  it("cambia solo el texto del ambiguo elegido y conserva el orden", () => {
    const desordenados = [...cot.items].reverse();
    expect(listaConEleccion(desordenados, aceite, palma)).toBe(LISTA_ELEGIDA);
  });

  it("antepone la cantidad cuando es mayor que 1", () => {
    const items: ItemCotizado[] = [
      { indice: 0, texto: "leche", estado: "resuelto" },
      { indice: 1, texto: "3 aceites", estado: "ambiguo", cantidad: 3 },
      { indice: 2, texto: "jabón", estado: "ambiguo" },
    ];
    expect(listaConEleccion(items, items[1], palma)).toBe("leche, 3 Aceite de palma Real 750 ml, jabón");
  });
});

describe("listaConElecciones", () => {
  it("cambia el texto de todos los ambiguos elegidos en una sola lista", () => {
    const items: ItemCotizado[] = [
      { indice: 0, texto: "aceite", estado: "ambiguo" },
      { indice: 1, texto: "leche", estado: "resuelto" },
      { indice: 2, texto: "2 jabones", estado: "ambiguo", cantidad: 2 },
    ];
    const jabon = { ...palma, grupo_id: 999, nombre: "Jabón Protex 110 g", presentacion: "110 g" };
    expect(listaConElecciones(items, [{ item: items[0], opcion: palma }, { item: items[2], opcion: jabon }])).toBe(
      "Aceite de palma Real 750 ml, leche, 2 Jabón Protex 110 g",
    );
  });
});

describe("nombreConPresentacion", () => {
  it("agrega la presentación solo si el nombre no la trae", () => {
    expect(nombreConPresentacion({ nombre: "Aceite Canola Mazola", presentacion: "946 ml" })).toBe("Aceite Canola Mazola 946 ml");
    expect(nombreConPresentacion({ nombre: "Aceite de palma Real 750 ml", presentacion: "750 ml" })).toBe("Aceite de palma Real 750 ml");
    expect(nombreConPresentacion({ nombre: "Arroz Gallo Dorado 1kg", presentacion: "1 kg" })).toBe("Arroz Gallo Dorado 1kg");
    expect(nombreConPresentacion({ nombre: "Huevos", presentacion: null })).toBe("Huevos");
  });
});

describe("Inicio: elegir una opción de un ambiguo", () => {
  beforeEach(() => cotizar.mockReset());

  const cotizarYElegir = async (segunda: () => void) => {
    cotizar.mockResolvedValueOnce(cot);
    segunda();
    render(
      <MemoryRouter>
        <Inicio />
      </MemoryRouter>,
    );
    await userEvent.type(screen.getByLabelText("Tu lista de compras"), "2 litros de leche, arroz, aceite");
    await userEvent.click(screen.getByRole("button", { name: "Comparar precios" }));
    await userEvent.click(await screen.findByRole("button", { name: /Aceite de palma Real/ }));
  };

  it("vuelve a cotizar con `lista` (no con `items`) para no amarrar los genéricos", async () => {
    const resuelta = await crearClienteEjemplos({ demoraMs: 0, persistir: false }).cotizar({ lista: LISTA_ELEGIDA });
    let terminar!: (c: Cotizacion) => void;
    await cotizarYElegir(() => cotizar.mockReturnValueOnce(new Promise((ok) => (terminar = ok))));

    expect(cotizar).toHaveBeenLastCalledWith({ lista: LISTA_ELEGIDA });
    expect(screen.getByRole("status")).toHaveTextContent("Recalculando con tu elección");
    // la opción tocada muestra que está cargando y los montos viejos quedan marcados como ocupados
    expect(screen.getByRole("button", { name: /Aceite de palma Real/ })).toHaveTextContent("Recalculando…");
    expect(screen.getByRole("region", { name: "Resultado de la cotización" })).toHaveAttribute("aria-busy", "true");
    terminar(resuelta);
    expect(await screen.findByLabelText("Tu lista de compras")).toHaveValue(LISTA_ELEGIDA);
    expect(screen.queryByRole("button", { name: /Aceite de palma Real/ })).not.toBeInTheDocument();
  });

  it("si el modelo no responde (503) muestra el mensaje y deja elegir de nuevo", async () => {
    await cotizarYElegir(() =>
      cotizar.mockRejectedValueOnce(new ApiError(503, "El servicio de IA no está disponible. Intenta de nuevo en un momento.")),
    );
    expect(await screen.findByText(/no está disponible/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Aceite de palma Real/ })).toBeEnabled();
  });
});
