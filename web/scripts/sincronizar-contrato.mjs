// Copia los ejemplos del contrato (contratos/ejemplos/*.json) a src/api/ejemplos/.
// El contexto de build de la imagen es web/, así que no ve contratos/: por eso la copia.
// Correr con `npm run contrato` cada vez que cambie el contrato.
import { copyFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const aqui = dirname(fileURLToPath(import.meta.url));
const origen = join(aqui, "..", "..", "contratos", "ejemplos");
const destino = join(aqui, "..", "src", "api", "ejemplos");
const archivos = readdirSync(origen).filter((f) => f.endsWith(".json"));
for (const f of archivos) copyFileSync(join(origen, f), join(destino, f));
console.log(`${archivos.length} ejemplos copiados a src/api/ejemplos/`);
