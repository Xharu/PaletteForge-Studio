import type { ArtDirectionVariant, PaletteSwatch } from "./curated-artworks";

export const REFERENCE_LEVELS = [
  { id: "A", label: "Palette Only", description: "Aplica los cinco colores y conserva la distribución base del tema." },
  { id: "B", label: "Palette + Style", description: "Ajusta el ritmo, el espaciado y la escala de los motivos con influencia 100." },
  { id: "C", label: "Palette + Style + Composition", description: "Añade una estrategia que redistribuye el motivo, el título y los controles, con influencia 100." },
] as const;

type ReferenceLevel = (typeof REFERENCE_LEVELS)[number]["id"];

interface ReferenceExample {
  readonly id: string;
  readonly label: string;
  readonly alt: string;
  readonly theme: ArtDirectionVariant;
  readonly palette: readonly PaletteSwatch[];
  readonly outputs: Record<ReferenceLevel, { readonly src: string; readonly strategy: string; readonly alt: string }>;
}

const directory = "/images/reference-demo";
const base = "Estructura base";

export const REFERENCE_EXAMPLES: readonly ReferenceExample[] = [
  {
    id: "grid",
    label: "Grid",
    alt: "Retícula irregular de rectángulos sobre un fondo oscuro, recorrida por una línea naranja quebrada.",
    theme: "ORBIT",
    palette: [
      { hex: "#384456", rgb: [56, 68, 86], share: 0.444 },
      { hex: "#121924", rgb: [18, 25, 36], share: 0.36575 },
      { hex: "#9A6049", rgb: [154, 96, 73], share: 0.0805 },
      { hex: "#587F8C", rgb: [88, 127, 140], share: 0.0775 },
      { hex: "#C9BFAC", rgb: [201, 191, 172], share: 0.03225 },
    ],
    outputs: {
      A: { src: `${directory}/grid-a-title.png`, strategy: base, alt: "ORBIT con un panel de mandos a la izquierda y un planeta sobre la retícula a la derecha." },
      B: { src: `${directory}/grid-b-title.png`, strategy: base, alt: "ORBIT conserva el panel de mandos y modifica la escala del planeta y el trazado de la retícula." },
      C: { src: `${directory}/grid-c-title.png`, strategy: "Telemetría lateral", alt: "ORBIT distribuye título y mandos fuera del panel original, con el planeta en una región independiente a la derecha." },
    },
  },
  {
    id: "curves",
    label: "Curves",
    alt: "Arcos verdes concéntricos y un disco claro desplazados a la izquierda sobre un fondo oscuro.",
    theme: "ELYSIUM",
    palette: [
      { hex: "#12191D", rgb: [18, 25, 29], share: 0.3896788990825688 },
      { hex: "#B7CCAB", rgb: [183, 204, 171], share: 0.2313073394495413 },
      { hex: "#6A8E7F", rgb: [106, 142, 127], share: 0.19415137614678898 },
      { hex: "#40564C", rgb: [64, 86, 76], share: 0.14323394495412844 },
      { hex: "#F3E7CE", rgb: [243, 231, 206], share: 0.041628440366972476 },
    ],
    outputs: {
      A: { src: `${directory}/curves-a-title.png`, strategy: base, alt: "ELYSIUM alinea título, emblema lunar y navegación sobre un eje central." },
      B: { src: `${directory}/curves-b-title.png`, strategy: base, alt: "ELYSIUM mantiene el eje central con un motivo lunar más pequeño y más separación entre los controles." },
      C: { src: `${directory}/curves-c-title.png`, strategy: "Asimetría orgánica", alt: "ELYSIUM separa el emblema lunar a la izquierda del título y de los tres controles escalonados a la derecha." },
    },
  },
];

export function referenceImage(id: string) {
  return `${directory}/${id}-reference.png`;
}
