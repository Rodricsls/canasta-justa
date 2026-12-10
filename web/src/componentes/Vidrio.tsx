import type { ButtonHTMLAttributes } from "react";
import { LiquiGlass, type LiquiGlassProps } from "@liqui-design/glass";
import "@liqui-design/glass/tokens.css";

/**
 * Superficie de "liquid glass" con @liqui-design/glass (el motor de liqui.design): refracta
 * de verdad lo que pasa por detrás en Chromium y cae a vidrio esmerilado en Safari y Firefox.
 * Se usa solo en lo que flota sobre el contenido (barra, modal, aviso breve) y en el botón del
 * ticket, que tiene una trama detrás que refractar. Sobre un fondo liso el vidrio no se nota.
 */
export function Vidrio(props: LiquiGlassProps) {
  return <LiquiGlass frost={0.3} {...props} />;
}

/**
 * Botón de vidrio. El vidrio envuelve un <button> nativo, en lugar de meter sus capas dentro
 * del botón (sería HTML inválido): se conservan el envío de formularios, el foco y el teclado.
 */
export function BotonVidrio({ className, ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <Vidrio radius={12} bezel={14} refraction={90} className="vidrio-boton" contentClassName="vidrio-boton-contenido">
      <button className={className ? `boton-vidrio ${className}` : "boton-vidrio"} {...props} />
    </Vidrio>
  );
}
