import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { EXTERNAL_URLS } from "@/lib/tokens";

export function FinalCtaSection() {
  return (
    <section className="bg-[#101214] py-20 sm:py-28">
      <Container>
        <div className="mx-auto max-w-3xl text-center">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#E5B77C]">
            PALETTE FORGE STUDIO
          </p>
          <h2 className="mt-4 font-display text-4xl font-semibold leading-tight tracking-tight text-[#F1EEE8] sm:text-5xl">
            Cada pintura es el comienzo de un nuevo universo visual.
          </h2>
          <p className="mx-auto mt-5 max-w-xl font-heading text-sm leading-relaxed text-[#B1B6BF] sm:text-base">
            Explora las 400 obras CC0, inspecciona matrices WCAG y exporta
            pantallas, kits de assets o láminas editoriales A4 en tiempo real.
          </p>

          <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
            <Button
              href={EXTERNAL_URLS.studio}
              external
              variant="primary"
              size="md"
            >
              Launch Studio
            </Button>
            <Button
              href={EXTERNAL_URLS.swaggerDocs}
              external
              variant="secondary"
              size="md"
            >
              API Docs
            </Button>
            <Button
              href={EXTERNAL_URLS.github}
              external
              variant="ghost"
              size="md"
            >
              GitHub
            </Button>
          </div>
        </div>
      </Container>
    </section>
  );
}
