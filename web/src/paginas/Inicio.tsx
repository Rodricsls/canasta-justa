import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type Cotizacion, type GrupoResumen, type ResultadoImagen } from "../api";
import { Cargando, EsqueletoResultado, MensajeError, Vacio } from "../componentes/Estados";
import { GuardarCanasta } from "../componentes/GuardarCanasta";
import { ResultadoCotizacion } from "../componentes/ResultadoCotizacion";
import { TarjetaProducto } from "../componentes/TarjetaProducto";
import { type Eleccion, listaConElecciones } from "../lib/eleccion";

type Modo = "lista" | "buscar" | "foto";
const MODOS: { id: Modo; texto: string }[] = [
  { id: "lista", texto: "Mi lista" },
  { id: "buscar", texto: "Buscar producto" },
  { id: "foto", texto: "Por foto" },
];

export function Inicio() {
  const [params, setParams] = useSearchParams();
  const modo = (MODOS.find((m) => m.id === params.get("modo"))?.id ?? "lista") as Modo;
  return (
    <div className="pila-grande">
      <section className="portada">
        <h1>
          ¿Dónde te sale <span className="resaltado">más barata</span> la compra?
        </h1>
        <p>Escribe tu lista como la dirías y comparamos el total en cada supermercado, por precio unitario.</p>
      </section>
      <div className="pestanas" role="tablist" aria-label="Cómo quieres buscar">
        {MODOS.map((m) => (
          <button
            key={m.id}
            role="tab"
            type="button"
            aria-selected={modo === m.id}
            className={modo === m.id ? "pestana activa" : "pestana"}
            onClick={() => setParams(m.id === "lista" ? {} : { modo: m.id }, { replace: true })}
          >
            {m.texto}
          </button>
        ))}
      </div>
      <div role="tabpanel">
        {modo === "lista" && <CotizarLista />}
        {modo === "buscar" && <BuscarProducto qInicial={params.get("q") ?? ""} />}
        {modo === "foto" && <IdentificarFoto />}
      </div>
    </div>
  );
}

const EJEMPLOS = [
  "2 litros de leche, arroz de libra, papel higiénico, aceite",
  "Huevos, frijol negro, azúcar 2 lb, café, jabón para ropa",
  "Pasta dental, shampoo, desodorante, papel higiénico de 12 rollos",
];
const MAX_LISTA = 1000;

function CotizarLista() {
  const [lista, setLista] = useState("");
  const [cot, setCot] = useState<Cotizacion>();
  const [cargando, setCargando] = useState(false);
  const [eligiendo, setEligiendo] = useState(false);
  const [error, setError] = useState<unknown>();
  // Al cotizar, el resultado queda debajo del formulario: se desplaza la vista hasta él.
  const zonaResultado = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!cargando && !cot) return;
    const suave = !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    zonaResultado.current?.scrollIntoView?.({ behavior: suave ? "smooth" : "auto", block: "start" });
  }, [cargando, cot]);

  const cotizar = async () => {
    const texto = lista.trim();
    if (texto.length < 2) {
      setError(new Error("Escribe al menos un producto."));
      return;
    }
    setCargando(true);
    setError(undefined);
    setCot(undefined);
    try {
      setCot(await api.cotizar({ lista: texto }));
    } catch (e) {
      setError(e);
    } finally {
      setCargando(false);
    }
  };

  // Al elegir las opciones de los ambiguos, se re-cotiza una sola vez la lista con el texto de
  // cada ambiguo cambiado por su opción (ver listaConElecciones). Es una llamada más al modelo.
  const elegir = async (elecciones: Eleccion[]) => {
    if (!cot || elecciones.length === 0) return;
    const nuevaLista = listaConElecciones(cot.items, elecciones);
    setEligiendo(true);
    setError(undefined);
    try {
      setCot(await api.cotizar({ lista: nuevaLista }));
      setLista(nuevaLista);
    } catch (e) {
      setError(e);
    } finally {
      setEligiendo(false);
    }
  };

  const itemsParaGuardar = (cot?.items ?? [])
    .filter((i) => i.estado === "resuelto" && i.grupo_id != null)
    .map((i) => ({ grupo_id: i.grupo_id!, cantidad: i.cantidad ?? 1 }));

  return (
    <div className="pila-grande">
      <form
        className="tarjeta pila"
        onSubmit={(e) => {
          e.preventDefault();
          void cotizar();
        }}
      >
        <label htmlFor="lista" className="etiqueta-campo">
          Tu lista de compras
        </label>
        <textarea
          id="lista"
          rows={4}
          maxLength={MAX_LISTA}
          placeholder="Ej.: 2 litros de leche, arroz, papel higiénico de 12 rollos…"
          value={lista}
          onChange={(e) => setLista(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void cotizar();
          }}
        />
        <div className="fila fila-separada">
          <div className="chips">
            <span className="texto-suave chico">Prueba con:</span>
            {EJEMPLOS.map((ej) => (
              <button key={ej} type="button" className="chip" onClick={() => setLista(ej)}>
                {ej.split(",")[0]}…
              </button>
            ))}
          </div>
          <span className="texto-suave chico">
            {lista.length}/{MAX_LISTA}
          </span>
        </div>
        <button type="submit" className="boton boton-grande boton-cta" disabled={cargando}>
          {cargando ? "Cotizando…" : "Comparar precios"}
        </button>
      </form>
      <div ref={zonaResultado} className="pila-grande zona-resultado">
      {cargando && (
        <>
          <Cargando texto="Leyendo tu lista y comparando precios…" />
          <EsqueletoResultado />
        </>
      )}
      {error !== undefined && <MensajeError error={error} reintentar={cot ? undefined : () => void cotizar()} />}
      {cot && (
        <ResultadoCotizacion
          cotizacion={cot}
          alElegir={elegir}
          eligiendo={eligiendo}
          acciones={<GuardarCanasta items={itemsParaGuardar} />}
        />
      )}
      </div>
    </div>
  );
}

function BuscarProducto({ qInicial }: { qInicial: string }) {
  const [, setParams] = useSearchParams();
  const [texto, setTexto] = useState(qInicial);
  const [resultados, setResultados] = useState<GrupoResumen[]>();
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<unknown>();

  const buscar = async () => {
    const q = texto.trim();
    if (q.length < 2) {
      setError(new Error("Escribe al menos 2 letras."));
      return;
    }
    setParams({ modo: "buscar", q }, { replace: true });
    setCargando(true);
    setError(undefined);
    try {
      setResultados(await api.buscar(q, 12));
    } catch (e) {
      setError(e);
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="pila-grande">
      <form
        className="tarjeta fila buscador"
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          void buscar();
        }}
      >
        <input
          aria-label="Producto a buscar"
          type="search"
          minLength={2}
          maxLength={100}
          placeholder="Ej.: papel de baño, leche deslactosada…"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
        />
        <button type="submit" className="boton" disabled={cargando}>
          Buscar
        </button>
      </form>
      {cargando && <Cargando texto="Buscando…" />}
      {error !== undefined && <MensajeError error={error} reintentar={() => void buscar()} />}
      {!cargando && resultados && resultados.length === 0 && (
        <Vacio titulo="No encontramos ese producto">Prueba con otra palabra o con la marca.</Vacio>
      )}
      {!cargando && resultados && resultados.length > 0 && (
        <div className="rejilla">
          {resultados.map((g) => (
            <TarjetaProducto key={g.grupo_id} grupo={g} />
          ))}
        </div>
      )}
    </div>
  );
}

const MAX_FOTO = 5 * 1024 * 1024;

function IdentificarFoto() {
  const [vista, setVista] = useState<string>();
  const [resultado, setResultado] = useState<ResultadoImagen>();
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<unknown>();

  const enviar = async (archivo: File | undefined) => {
    setResultado(undefined);
    setError(undefined);
    if (!archivo) return;
    if (!["image/jpeg", "image/png"].includes(archivo.type)) {
      setError(new Error("La foto debe ser JPEG o PNG."));
      return;
    }
    if (archivo.size > MAX_FOTO) {
      setError(new Error("La foto pesa más de 5 MB. Prueba con una más pequeña."));
      return;
    }
    if (vista) URL.revokeObjectURL(vista);
    setVista(URL.createObjectURL(archivo));
    setCargando(true);
    try {
      setResultado(await api.identificarFoto(archivo));
    } catch (e) {
      setError(e);
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="pila-grande">
      <div className="tarjeta pila">
        <p>¿No sabes cómo se llama? Toma una foto del producto y lo buscamos por ti.</p>
        <label className="subir">
          <input type="file" accept="image/jpeg,image/png" onChange={(e) => void enviar(e.target.files?.[0])} />
          <span className="boton">Elegir o tomar foto</span>
          <span className="texto-suave chico">JPEG o PNG, máximo 5 MB</span>
        </label>
        {vista && <img src={vista} alt="Foto enviada" className="foto-vista" />}
      </div>
      {cargando && <Cargando texto="Mirando la foto…" />}
      {error !== undefined && <MensajeError error={error} />}
      {resultado && (
        <div className="pila">
          <p className="texto-suave">
            Vimos: <em>{resultado.descripcion}</em>
          </p>
          {resultado.candidatos.length === 0 ? (
            <Vacio titulo="No reconocimos un producto del catálogo">Prueba con otra foto o búscalo por nombre.</Vacio>
          ) : (
            <div className="rejilla">
              {resultado.candidatos.map((g) => (
                <TarjetaProducto key={g.grupo_id} grupo={g} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
