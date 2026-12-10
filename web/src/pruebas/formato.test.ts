import { fecha, pct, q, unidad } from "../lib/formato";

describe("formato", () => {
  it("muestra quetzales con 2 decimales sin recalcular", () => {
    expect(q(32)).toBe("Q32.00");
    expect(q(1.25)).toBe("Q1.25");
    expect(q(1234.5)).toBe("Q1,234.50");
    expect(q(null)).toBe("—");
  });
  it("porcentaje, fecha y precio unitario", () => {
    expect(pct(3.76)).toBe("3.76 %");
    expect(fecha("2026-12-10")).toMatch(/10.*dic.*2026/);
    expect(unidad(28.67, "litro")).toBe("Q28.67 / litro");
    expect(unidad(null, "litro")).toBe("");
  });
});
