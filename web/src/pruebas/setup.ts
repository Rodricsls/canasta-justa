import "@testing-library/jest-dom/vitest";

// jsdom no trae ResizeObserver, CSS.supports ni canvas; el vidrio (@liqui-design/glass) los usa para medir
// la superficie y dibujar su mapa de refracción. En las pruebas basta con que no fallen.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
HTMLCanvasElement.prototype.getContext = (() => null) as unknown as typeof HTMLCanvasElement.prototype.getContext;
if (typeof CSS === "undefined" || typeof CSS.supports !== "function") {
  Object.defineProperty(globalThis, "CSS", { value: { supports: () => false }, configurable: true });
}
