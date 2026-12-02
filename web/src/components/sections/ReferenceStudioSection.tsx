import { ReferenceComparison } from "@/components/showcase/ReferenceComparison";
import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { referenceStudioLaunch } from "@/lib/site-url";
import { EXTERNAL_URLS } from "@/lib/tokens";

const steps = [
  "Sube una imagen de referencia.",
  "Extrae su paleta de cinco colores.",
  "Analiza orientación, ritmo y peso visual.",
  "Elige una de las cinco direcciones o usa AUTO.",
  "Selecciona el nivel y ajusta la influencia.",
  "Genera y descarga los recursos.",
] as const;

export function ReferenceStudioSection() {
  const launch = referenceStudioLaunch(process.env.NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED, EXTERNAL_URLS.studio);

  return (
    <section id="reference-studio" tabIndex={-1} className="border-b border-[var(--pf-border)] bg-[var(--pf-surface)] py-16 sm:py-24">
      <Container>
        <div className="grid gap-8 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)] lg:gap-16">
          <div>
            <SectionHeading
              kicker="REFERENCE STUDIO"
              title="Tu referencia. Tu propio universo."
              subtitle="Transforma tu propia inspiración visual en una paleta, una dirección artística y una composición original."
            />
            <p className="mt-4 max-w-xl text-base leading-relaxed text-[var(--pf-muted)]">
              El motor extrae color y estima orientación, regularidad y distribución de masas mediante heurísticas.
              A partir de ese perfil, dibuja los recursos con generación procedural. AUTO puntúa afinidades entre temas con reglas interpretables.
            </p>
            <div className="mt-5">
              {launch ? (
                <>
                  <Button href={launch} external>Launch Reference Studio</Button>
                  <p className="mt-2 text-sm text-[var(--pf-muted)]">En Creative Studio, selecciona Reference Studio en la barra lateral.</p>
                </>
              ) : (
                <p className="font-heading text-sm text-[var(--pf-primary)]">Próximamente en Creative Studio</p>
              )}
            </div>
          </div>
          <div className="border-l border-[var(--pf-border)] pl-5 sm:pl-6">
            <h3 className="font-heading text-base font-semibold">De la imagen al recurso</h3>
            <ol className="ml-5 mt-3 list-decimal space-y-2 text-sm leading-relaxed text-[var(--pf-muted)] marker:font-mono marker:text-[var(--pf-primary)]">
              {steps.map((step) => <li className="pl-1" key={step}>{step}</li>)}
            </ol>
            <p className="mt-4 text-sm leading-relaxed text-[var(--pf-muted)]">
              Hay 15 estrategias para Title Screen y HUD, tres niveles de adaptación y dos modos cromáticos, Strict y Flexible.
              Puedes reproducir variaciones con semillas y exportar pantallas, assets, pósteres y kits ZIP.
            </p>
          </div>
        </div>
        <ReferenceComparison />
      </Container>
    </section>
  );
}
