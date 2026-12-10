import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
// Tipografía de HunterPrice (Ubuntu), empaquetada con la app: no se pide a Google Fonts.
import "@fontsource/ubuntu/latin-400.css";
import "@fontsource/ubuntu/latin-500.css";
import "@fontsource/ubuntu/latin-700.css";
import "@fontsource/ubuntu-mono/latin-400.css";
import "@fontsource/ubuntu-mono/latin-700.css";
import "./estilos.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
