// Punto de entrada del módulo de API: lee window.CONFIG (config.js) y elige el cliente.
import type { ClienteApi } from "./cliente";
import { crearClienteEjemplos } from "./ejemplos";
import { crearClienteReal } from "./real";

declare global {
  interface Window {
    CONFIG?: { API_URL?: string; MODO_DATOS?: string };
  }
}

export type ModoDatos = "real" | "ejemplos";

export const config = {
  apiUrl: window.CONFIG?.API_URL || "http://localhost:8000",
  modo: (window.CONFIG?.MODO_DATOS === "ejemplos" ? "ejemplos" : "real") as ModoDatos,
};

export const api: ClienteApi =
  config.modo === "ejemplos" ? crearClienteEjemplos() : crearClienteReal(config.apiUrl);

export { ApiError, mensajeDeError } from "./cliente";
export type { ClienteApi } from "./cliente";
export * from "./tipos";
