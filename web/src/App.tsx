import { useEffect, useState } from "react";
import { BrowserRouter, Link, NavLink, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { api, config } from "./api";
import { Vidrio } from "./componentes/Vidrio";
import { useCanastasGuardadas } from "./lib/hooks";
import { Canasta } from "./paginas/Canasta";
import { Inicio } from "./paginas/Inicio";
import { MisCanastas } from "./paginas/MisCanastas";
import { NoEncontrada } from "./paginas/NoEncontrada";
import { Producto } from "./paginas/Producto";

/** Total de avisos sin leer de las canastas recordadas; se actualiza al navegar. */
function useAvisosNoLeidos(): number {
  const guardadas = useCanastasGuardadas();
  const { pathname } = useLocation();
  const [total, setTotal] = useState(0);
  const ids = guardadas.map((g) => g.id).join(",");
  useEffect(() => {
    let vigente = true;
    Promise.allSettled(guardadas.map((g) => api.canasta(g.id))).then((rs) => {
      if (!vigente) return;
      setTotal(rs.reduce((s, r) => s + (r.status === "fulfilled" ? r.value.avisos_no_leidos : 0), 0));
    });
    return () => {
      vigente = false;
    };
  }, [ids, pathname]);
  return total;
}

function Plantilla() {
  const noLeidos = useAvisosNoLeidos();
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <>
      <a href="#contenido" className="saltar">Ir al contenido</a>
      <header className="barra">
        <Vidrio className="contenedor barra-vidrio" contentClassName="barra-interior" radius={20} bezel={18} refraction={110} elevated>
          <Link to="/" className="marca">
            <img src="/favicon.svg" alt="" width={28} height={28} />
            Canasta Justa
          </Link>
          <nav aria-label="Principal" className="nav">
            <NavLink to="/" end>Cotizar</NavLink>
            <NavLink to="/canastas">
              Mis canastas
              {noLeidos > 0 && (
                <span className="contador" aria-label={`${noLeidos} avisos sin leer`}>{noLeidos}</span>
              )}
            </NavLink>
          </nav>
        </Vidrio>
      </header>
      {config.modo === "ejemplos" && (
        <div className="banda-ejemplos" role="note">
          Modo de ejemplos: datos ilustrativos del contrato, sin conexión al servidor.
        </div>
      )}
      <main id="contenido" className="contenedor">
        <Outlet />
      </main>
      <footer className="pie contenedor">
        Canasta Justa · Hackathon de Product Development, Universidad Galileo · Los precios se actualizan una vez al día.
      </footer>
    </>
  );
}

export function Rutas() {
  return (
    <Routes>
      <Route element={<Plantilla />}>
        <Route index element={<Inicio />} />
        <Route path="producto/:id" element={<Producto />} />
        <Route path="canastas" element={<MisCanastas />} />
        <Route path="canasta/:id" element={<Canasta />} />
        <Route path="*" element={<NoEncontrada />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Rutas />
    </BrowserRouter>
  );
}
