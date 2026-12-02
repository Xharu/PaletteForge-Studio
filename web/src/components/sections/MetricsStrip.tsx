import { Container } from "@/components/ui/Container";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";

const PRODUCT_METRICS = [
  {
    value: "400",
    label: "Obras CC0",
    detail: "Cleveland Museum of Art verificadas registro por registro",
  },
  {
    value: "5",
    label: "Colores por paleta",
    detail: "Extracción determinista K-means (k=5, semilla 42)",
  },
  {
    value: String(CURATED_ARTWORKS.length),
    label: "Direcciones artísticas",
    detail: "De la fantasía oscura al surrealismo etéreo",
  },
  {
    value: "2",
    label: "Modos de generación",
    detail: "Strict Academic Mode y Flexible Creative Mode",
  },
] as const;

export function MetricsStrip() {
  return (
    <section
      aria-label="Métricas reales del proyecto"
      className="border-b border-[#353B43] bg-[#191C20]"
    >
      <Container>
        <div className="grid grid-cols-2 divide-x divide-y divide-[#353B43] lg:grid-cols-4 lg:divide-y-0">
          {PRODUCT_METRICS.map((item) => (
            <div key={item.label} className="px-4 py-7 sm:px-6">
              <p className="font-display text-4xl font-semibold tracking-tight text-[#E5B77C] sm:text-5xl">
                {item.value}
              </p>
              <p className="mt-2 font-heading text-sm font-medium text-[#F1EEE8]">
                {item.label}
              </p>
              <p className="mt-1 font-sans text-xs leading-relaxed text-[#B1B6BF]">
                {item.detail}
              </p>
            </div>
          ))}
        </div>
      </Container>
    </section>
  );
}
