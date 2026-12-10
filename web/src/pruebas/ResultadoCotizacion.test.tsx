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
    expect(alElegir).toHaveBeenCalledWith(expect.objectContaining({ texto: "aceite" }), expect.objectContaining({ grupo_id: 311 }));
  });
});
