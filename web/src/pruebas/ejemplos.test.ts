import { crearClienteEjemplos } from "../api/ejemplos";

describe("cliente de ejemplos (sin backend)", () => {
  const api = crearClienteEjemplos({ demoraMs: 0, persistir: false });

  it("cotiza una lista con el ejemplo del contrato", async () => {
    const c = await api.cotizar({ lista: "2 litros de leche, arroz, aceite" });
    expect(c.tienda_unica.cadena_id).toBe("latorre");
    expect(c.pendientes.ambiguos).toEqual([3]);
  });

  it("simula los errores del contrato con #503", async () => {
    await expect(api.cotizar({ lista: "leche #503" })).rejects.toMatchObject({ status: 503 });
  });

  it("crea una canasta y la edita en memoria", async () => {
    const c = await api.crearCanasta({ nombre: "Prueba", items: [{ grupo_id: 101, cantidad: 1 }] });
    expect(c.items).toHaveLength(1);
    let d = await api.agregarItem(c.id, { grupo_id: 101, cantidad: 2 });
    expect(d.items[0].cantidad).toBe(3); // si ya está, suma la cantidad
    d = await api.agregarItem(c.id, { grupo_id: 310, cantidad: 1 });
    d = await api.cambiarCantidad(c.id, d.items[1].id, 4);
    expect(d.items[1].cantidad).toBe(4);
    d = await api.quitarItem(c.id, d.items[0].id);
    expect(d.items.map((i) => i.grupo_id)).toEqual([310]);
    d = await api.cambiarCanasta(c.id, { excluir_cadenas: ["walmart"] });
    const cot = await api.cotizacionCanasta(c.id);
    expect(cot.por_cadena.map((t) => t.cadena_id)).toEqual(["latorre"]);
    await api.borrarCanasta(c.id);
    await expect(api.canasta(c.id)).rejects.toMatchObject({ status: 404 });
  });

  it("marca avisos y actualiza el contador", async () => {
    const id = "7f3c2a9e-4b1d-4c8e-9a2f-1d5e6b7c8a90";
    const [primero] = await api.avisos(id);
    await api.marcarAviso(id, primero.id, true);
    expect((await api.canasta(id)).avisos_no_leidos).toBe(0);
  });
});
