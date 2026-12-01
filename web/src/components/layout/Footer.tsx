import { Container } from "@/components/ui/Container";
import { EXTERNAL_URLS } from "@/lib/tokens";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-[#353B43] bg-[#191C20]">
      <Container className="py-10">
        <div className="grid gap-8 md:grid-cols-3">
          <div>
            <p className="font-display text-lg font-semibold text-[#F1EEE8]">
              Palette Forge Studio
            </p>
            <p className="mt-2 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              From museum to game-ready color. Herramienta de preproducción
              cromática basada en pinturas CC0, K-means, WCAG 2.1 y renderizado
              determinista.
            </p>
          </div>

          <div>
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-[#E5B77C]">
              Licencia y Procedencia
            </p>
            <p className="mt-2 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              Obras de dominio público (CC0) del{" "}
              <span className="text-[#F1EEE8]">
                Cleveland Museum of Art Open Access
              </span>
              . Tipografías locales bajo licencia SIL Open Font License (OFL).
            </p>
          </div>

          <nav aria-label="Plataforma">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-[#E5B77C]">
              Plataforma
            </p>
            <ul className="mt-2 flex flex-col gap-1.5 font-heading text-xs">
              <li>
                <a
                  href={EXTERNAL_URLS.studio}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-7 items-center text-[#F1EEE8] underline decoration-current underline-offset-4 hover:text-[#E5B77C] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C]"
                >
                  Launch Studio (Streamlit)
                </a>
              </li>
              <li>
                <a
                  href={EXTERNAL_URLS.swaggerDocs}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-7 items-center text-[#F1EEE8] underline decoration-current underline-offset-4 hover:text-[#E5B77C] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C]"
                >
                  API REST Swagger Docs
                </a>
              </li>
              <li>
                <a
                  href={EXTERNAL_URLS.github}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-7 items-center text-[#F1EEE8] underline decoration-current underline-offset-4 hover:text-[#E5B77C] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C]"
                >
                  Repositorio GitHub
                </a>
              </li>
            </ul>
          </nav>
        </div>

        <div className="mt-8 flex flex-col justify-between gap-2 border-t border-[#353B43] pt-6 font-mono text-[11px] text-[#B1B6BF] sm:flex-row">
          <span>PALETTE FORGE STUDIO // V1.0 FOUNDATION</span>
          <span>CC0 ARTWORKS · CONTRASTE WCAG · LOCAL OFL FONTS</span>
        </div>
      </Container>
    </footer>
  );
}
