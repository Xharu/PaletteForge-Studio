import { ChromaticLab } from "@/components/showcase/ChromaticLab";
import { GameExperienceViewer } from "@/components/showcase/GameExperienceViewer";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";

export function InteractiveShowcaseSection() {
  return (
    <>
      <section id="chromatic-lab" tabIndex={-1} className="border-b border-[var(--pf-border)] bg-[var(--pf-surface)] py-16 sm:py-24">
        <Container>
          <SectionHeading
            kicker="COLOR Y LEGIBILIDAD"
            title="Chromatic Lab"
            subtitle="Inspecciona los cinco colores extraídos de cada pintura y llévalos a tu proyecto."
          />
          <ChromaticLab />
        </Container>
      </section>
      <section className="border-b border-[var(--pf-border)] bg-background py-16 sm:py-24">
        <Container>
          <SectionHeading
            kicker="RECURSOS DE VIDEOJUEGO"
            title="Game Experience Viewer"
            subtitle="Explora pantallas temáticas y assets PNG de las tres colecciones. Descarga los archivos originales para incorporarlos a tu proyecto."
          />
          <GameExperienceViewer />
        </Container>
      </section>
    </>
  );
}
