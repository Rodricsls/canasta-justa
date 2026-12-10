import { Link } from "react-router-dom";
import { Vacio } from "../componentes/Estados";

export function NoEncontrada() {
  return (
    <Vacio titulo="Esta página no existe">
      <Link to="/">Volver al inicio</Link>
    </Vacio>
  );
}
