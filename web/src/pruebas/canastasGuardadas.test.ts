import { idDesdeEnlace, leerCanastas, MAX_CANASTAS, olvidarCanasta, recordarCanasta } from "../lib/canastasGuardadas";

const uuid = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;

describe("canastas guardadas en el navegador", () => {
  beforeEach(() => localStorage.clear());

  it(`impide guardar más de ${MAX_CANASTAS}`, () => {
    for (let i = 0; i < MAX_CANASTAS; i++) expect(recordarCanasta({ id: uuid(i), nombre: `c${i}` })).toBe(true);
    expect(recordarCanasta({ id: uuid(99), nombre: "una más" })).toBe(false);
    expect(leerCanastas()).toHaveLength(MAX_CANASTAS);
    // Renombrar una existente sí se puede aunque esté lleno.
    expect(recordarCanasta({ id: uuid(3), nombre: "renombrada" })).toBe(true);
    expect(leerCanastas().find((c) => c.id === uuid(3))?.nombre).toBe("renombrada");
  });

  it("olvida y tolera datos corruptos", () => {
    recordarCanasta({ id: uuid(1), nombre: "a" });
    olvidarCanasta(uuid(1));
    expect(leerCanastas()).toEqual([]);
    localStorage.setItem("canasta-justa:canastas", "{no json");
    expect(leerCanastas()).toEqual([]);
  });

  it("saca el id de un enlace pegado", () => {
    const id = "7f3c2a9e-4b1d-4c8e-9a2f-1d5e6b7c8a90";
    expect(idDesdeEnlace(`https://canasta.example/canasta/${id}`)).toBe(id);
    expect(idDesdeEnlace(id.toUpperCase())).toBe(id);
    expect(idDesdeEnlace("hola")).toBeNull();
  });
});
