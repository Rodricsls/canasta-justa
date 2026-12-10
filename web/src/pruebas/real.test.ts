import { ApiError } from "../api/cliente";
import { crearClienteReal } from "../api/real";

function respuesta(status: number, cuerpo?: unknown) {
  return new Response(cuerpo === undefined ? null : JSON.stringify(cuerpo), { status, headers: { "Content-Type": "application/json" } });
}

describe("cliente real", () => {
  it("usa la URL de config y arma la solicitud del contrato", async () => {
    const fetcher = vi.fn().mockResolvedValue(respuesta(200, { ok: true }));
    const api = crearClienteReal("http://api.local/", fetcher);
    await api.cotizar({ items: [{ grupo_id: 1, cantidad: 2 }] });
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe("http://api.local/cotizaciones");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ items: [{ grupo_id: 1, cantidad: 2 }] });
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");

    await api.buscar("papel de baño", 5);
    expect(fetcher.mock.calls[1][0]).toBe("http://api.local/productos/buscar?q=papel+de+ba%C3%B1o&limite=5");

    await api.cambiarCantidad("abc", 7, 3);
    expect(fetcher.mock.calls[2][0]).toBe("http://api.local/canastas/abc/items/7");
    expect(fetcher.mock.calls[2][1].method).toBe("PATCH");
  });

  it("204 al borrar no intenta leer JSON", async () => {
    const api = crearClienteReal("http://x", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(api.borrarCanasta("abc")).resolves.toBeUndefined();
  });

  it.each([
    [422, { detail: "La lista está vacía" }, "La lista está vacía"],
    [429, { detail: "rate limit" }, "muchas consultas"],
    [503, { detail: "x" }, "IA no respondió"],
    [404, { detail: "No existe la canasta" }, "No existe la canasta"],
  ])("traduce %i a un mensaje claro", async (status, cuerpo, esperado) => {
    const api = crearClienteReal("http://x", vi.fn().mockResolvedValue(respuesta(status, cuerpo)));
    const err = await api.cotizar({ lista: "leche" }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(status);
    expect(err.message).toContain(esperado);
  });

  it("sin conexión da status 0", async () => {
    const api = crearClienteReal("http://x", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const err = await api.salud().catch((e) => e);
    expect(err.status).toBe(0);
    expect(err.message).toMatch(/conectar/);
  });
});
