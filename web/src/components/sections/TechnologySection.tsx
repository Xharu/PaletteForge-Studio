import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { EXTERNAL_URLS } from "@/lib/tokens";

const TECH_PILLARS = [
  {
    code: "01 · DATASET CC0",
    title: "Cleveland Museum of Art Open Access",
    description:
      "400 pinturas de dominio público verificadas registro por registro (share_license_status = CC0), con caché local y atribución completa.",
  },
  {
    code: "02 · CLUSTERING",
    title: "Extracción cromática K-means",
    description:
      "Reducción determinista a 80 px de ancho y agrupamiento K-means (k=5, semilla 42) ordenando los cinco centros por proporción de área.",
  },
  {
    code: "03 · MACHINE LEARNING",
    title: "Predicción experimental año y departamento",
    description:
      "Seis modelos evaluados mediante validación cruzada de cinco particiones sobre 38 características cromáticas. Las predicciones son exploratorias. AUTO recomienda direcciones mediante reglas visuales independientes.",
  },
  {
    code: "04 · ACCESIBILIDAD",
    title: "Auditoría de contraste WCAG 2.1",
    description:
      "Cálculo de luminancia relativa sobre los 20 pares ordenados por paleta, exigiendo un mínimo de 4.5:1 en todo elemento textual.",
  },
  {
    code: "05 · MOTOR GRÁFICO",
    title: "Generación procedural determinista",
    description:
      "Pillow dibuja pantallas, cartas, atlas y pósteres con primitivas y tipografías locales. Los descriptores de una referencia pueden guiar el estilo y la composición.",
  },
  {
    code: "06 · BACKEND REST",
    title: "FastAPI y contratos Pydantic v2",
    description:
      "Carga única de artefactos al iniciar, validación estricta de entradas, formato único de errores y exportación determinista en PNG y ZIP.",
  },
] as const;

export function TechnologySection() {
  return (
    <section
      id="technology"
      tabIndex={-1}
      className="border-b border-[#353B43] bg-[#101214] py-16 sm:py-20"
    >
      <Container>
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-2xl flex-1">
            <SectionHeading
              kicker="04 · ARQUITECTURA E INGENIERÍA"
              title="Technology"
              subtitle="Pipeline reproducible de datos, análisis cromático y renderizado determinista expuesto mediante API REST."
            />
          </div>
          <Button
            href={EXTERNAL_URLS.swaggerDocs}
            external
            variant="secondary"
            size="sm"
          >
            Documentación Swagger
          </Button>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {TECH_PILLARS.map((pillar) => (
            <div
              key={pillar.code}
              className="border border-[#353B43] bg-[#191C20] p-5"
            >
              <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#E5B77C]">
                {pillar.code}
              </p>
              <h3 className="mt-2 font-heading text-base font-semibold text-[#F1EEE8]">
                {pillar.title}
              </h3>
              <p className="mt-2 font-sans text-xs leading-relaxed text-[#B1B6BF]">
                {pillar.description}
              </p>
            </div>
          ))}
        </div>
      </Container>
    </section>
  );
}
