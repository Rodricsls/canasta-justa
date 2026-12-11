import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import type { Cotizacion } from "../api";
import cotizacion from "../api/ejemplos/cotizacion.json";
import { ResultadoCotizacion } from "../componentes/ResultadoCotizacion";

vi.mock("../api", async (original) => {
  const real = await original<typeof import("../api")>();
  return {
    ...real,
    api: { cadenas: () => Promise.resolve([{ id: "walmart", nombre: "Walmart" }, { id: "latorre", nombre: "La Torre" }]) },
  };
});

describe("ResultadoCotizacion", () => {
  it("muestra tienda única, ahorros, faltantes, ambiguos y no encontrados tal como vienen", async () => {
    const alElegir = vi.fn();
    render(
      <MemoryRouter>
        <ResultadoCotizacion cotizacion={cotizacion as Cotizacion} alElegir={alElegir} />
      </MemoryRouter>,
    );
    const destacado = (await screen.findByText(/te sale más barata en/i)).closest(".destacado") as HTMLElement;
    expect(await within(destacado).findByText(/La Torre/)).toBeInTheDocument();
    expect(within(destacado).getByText("Q32.00")).toBeInTheDocument();
    expect(within(destacado).getByText("Q1.25")).toBeInTheDocument();
    expect(destacado).toHaveTextContent("3.76 %");

    expect(screen.getByText(/No tiene: Papel higiénico Suave 4 rollos/)).toBeInTheDocument();
    expect(screen.getByText("Equivalente")).toBeInTheDocument();
    expect(screen.getByText(/Confirma: 2 × 1 L/)).toBeInTheDocument();
    expect(screen.getByText("“velas aromáticas”")).toBeInTheDocument();
    expect(screen.getByText(/Dividir la compra no te ahorra más/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /Aceite de palma Real/ }));
    // con un solo ambiguo, elegir recalcula de inmediato
    expect(alElegir).toHaveBeenCalledWith([
      { item: expect.objectContaining({ texto: "aceite" }), opcion: expect.objectContaining({ grupo_id: 311 }) },
    ]);
  });

  it("con varios ambiguos junta las elecciones y recalcula una sola vez", async () => {
    const aceite = (cotizacion as Cotizacion).items.find((i) => i.texto === "aceite")!;
    const jabon = { ...aceite, indice: 9, texto: "jabón", opciones: aceite.opciones!.map((o) => ({ ...o, grupo_id: o.grupo_id + 1000, nombre: `Jabón ${o.grupo_id}` })) };
    const dos = { ...cotizacion, items: [...(cotizacion as Cotizacion).items, jabon] } as Cotizacion;
    const alElegir = vi.fn();
    render(
      <MemoryRouter>
        <ResultadoCotizacion cotizacion={dos} alElegir={alElegir} />
      </MemoryRouter>,
    );
    await userEvent.click(await screen.findByRole("button", { name: /Aceite de palma Real/ }));
    expect(alElegir).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: /Aceite de palma Real/ })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText(/Elegiste 1 de 2/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Jabón 311/ }));
    expect(alElegir).toHaveBeenCalledTimes(1);
    expect(alElegir.mock.calls[0][0].map((e: { opcion: { grupo_id: number } }) => e.opcion.grupo_id)).toEqual([311, 1311]);
  });

  it("si la lista no tiene productos (texto que no es una lista) lo dice y no muestra totales en Q0.00", async () => {
    const vacia = {
      ...cotizacion,
      items: [],
      por_cadena: cotizacion.por_cadena.map((t) => ({ ...t, total_comparable: 0, total_disponible: 0, faltantes: [] })),
      tienda_unica: { cadena_id: "", total_comparable: 0, ahorro_vs_mas_cara: 0, ahorro_pct: 0 },
      combinacion: { total: 0, ahorro_adicional: 0, asignacion: [] },
      pendientes: { ambiguos: [], no_encontrados: [] },
    } as Cotizacion;
    render(
      <MemoryRouter>
        <ResultadoCotizacion cotizacion={vacia} acciones={<button type="button">Guardar</button>} />
      </MemoryRouter>,
    );
    expect(await screen.findByText("No encontramos productos en tu lista.")).toBeInTheDocument();
    expect(screen.queryByText("Tiene todo")).not.toBeInTheDocument();
    expect(screen.queryByText("Q0.00")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Guardar" })).not.toBeInTheDocument();
  });
});
