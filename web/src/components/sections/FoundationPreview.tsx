import Image from "next/image";
import { Button } from "@/components/ui/Button";
import { ColorSwatch } from "@/components/ui/ColorSwatch";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";
import { EXTERNAL_URLS, STUDIO_TOKENS } from "@/lib/tokens";

const TOKEN_ENTRIES = [
  { name: "Canvas", hex: STUDIO_TOKENS.colors.canvas },
  { name: "Surface", hex: STUDIO_TOKENS.colors.surface },
  { name: "Border", hex: STUDIO_TOKENS.colors.border },
  { name: "Primary", hex: STUDIO_TOKENS.colors.primary },
  { name: "Text", hex: STUDIO_TOKENS.colors.text },
] as const;

export function FoundationPreview() {
  return (
    <main className="flex-1">
      {/* Minimal editorial hero for Phase 10D.1 foundation verification */}
      <section className="border-b border-[#353B43] py-16 sm:py-24">
        <Container>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#E5B77C]">
            From museum to game-ready color
          </p>
          <h1 className="mt-4 max-w-4xl font-display text-4xl font-semibold leading-[1.08] tracking-tight text-[#F1EEE8] sm:text-6xl">
            Paletas museográficas CC0 transformadas en sistemas visuales para
            videojuegos.
          </h1>
          <p className="mt-6 max-w-2xl font-heading text-base leading-relaxed text-[#B1B6BF] sm:text-lg">
            Infraestructura web oficial de Palette Forge Studio. Extracción
            cromática determinista, auditoría WCAG 2.1 y generación de pantallas
            y kits gráficos servidos desde FastAPI.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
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
              Explorar API Docs
            </Button>
          </div>
        </Container>
      </section>

      {/* Typography & Color Token verification */}
      <section id="visual-system" className="border-b border-[#353B43] py-14">
        <Container>
          <SectionHeading
            kicker="01 · SISTEMA VISUAL Y TIPOGRAFÍAS LOCALES"
            title="Tokens de Studio y Jerarquía Editorial"
            subtitle="Validación de tipografías locales OFL (Cormorant Garamond, Space Grotesk, IBM Plex Mono e Inter) sobre la paleta base del sistema."
          />

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {TOKEN_ENTRIES.map((token) => (
              <div
                key={token.name}
                className="rounded-[4px] border border-[#353B43] bg-[#191C20] p-3"
              >
                <div
                  className="h-10 w-full rounded-[2px] border border-[#353B43]"
                  style={{ backgroundColor: token.hex }}
                />
                <div className="mt-2.5 flex items-center justify-between font-mono text-xs">
                  <span className="text-[#F1EEE8]">{token.name}</span>
                  <span className="text-[#B1B6BF]">{token.hex}</span>
                </div>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* Curated Artworks verification */}
      <section id="curated-collection" className="py-16">
        <Container>
          <SectionHeading
            kicker="02 · COLECCIÓN CURADA"
            title="Tres Direcciones Artísticas Aprobadas"
            subtitle="Obras CC0 reales del Cleveland Museum of Art junto con sus cinco muestras K-means exactas y pantallas de título generadas."
          />

          <div className="mt-10 flex flex-col gap-12">
            {CURATED_ARTWORKS.map((artwork) => {
              const roleByHex = new Map<string, string>();
              roleByHex.set(artwork.roles.dark, "dark");
              roleByHex.set(artwork.roles.light, "light");
              roleByHex.set(artwork.roles.accent, "accent");

              return (
                <article
                  key={artwork.id}
                  className="rounded-[6px] border border-[#353B43] bg-[#191C20] p-6 sm:p-8"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-[#353B43] pb-4">
                    <div>
                      <span className="font-mono text-xs uppercase tracking-[0.16em] text-[#E5B77C]">
                        {artwork.variant} · {artwork.universe}
                      </span>
                      <h3 className="mt-1 font-display text-2xl font-semibold text-[#F1EEE8] sm:text-3xl">
                        {artwork.title}
                      </h3>
                      <p className="mt-1 font-sans text-sm text-[#B1B6BF]">
                        {artwork.artist} · {artwork.year} · CMA {artwork.id} (
                        {artwork.accessionNumber})
                      </p>
                    </div>
                    <span className="rounded-[4px] border border-[#353B43] bg-[#101214] px-2.5 py-1 font-mono text-xs text-[#F1EEE8]">
                      {artwork.license}
                    </span>
                  </div>

                  <p className="mt-4 font-heading text-sm text-[#B1B6BF]">
                    {artwork.directionSummary}
                  </p>

                  <div className="mt-6 grid gap-6 lg:grid-cols-2">
                    <div className="overflow-hidden rounded-[4px] border border-[#353B43] bg-[#101214] p-3">
                      <div className="relative aspect-[16/10] w-full">
                        <Image
                          src={artwork.images.painting}
                          alt={`Pintura original: ${artwork.title} de ${artwork.artist}`}
                          fill
                          sizes="(max-width: 1024px) 100vw, 50vw"
                          className="object-contain"
                        />
                      </div>
                      <p className="mt-2 font-mono text-[11px] text-[#B1B6BF]">
                        OBRA ORIGINAL CC0 · {artwork.department}
                      </p>
                    </div>

                    <div className="overflow-hidden rounded-[4px] border border-[#353B43] bg-[#101214] p-3">
                      <div className="relative aspect-video w-full">
                        <Image
                          src={artwork.images.titleScreen}
                          alt={`Pantalla de título ${artwork.variant} generada con los 5 colores de ${artwork.title}`}
                          fill
                          sizes="(max-width: 1024px) 100vw, 50vw"
                          className="object-contain"
                        />
                      </div>
                      <p className="mt-2 font-mono text-[11px] text-[#B1B6BF]">
                        TITLE SCREEN (1920×1080) · 5 COLORES ESTRICTOS · WCAG AA
                      </p>
                    </div>
                  </div>

                  <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-5">
                    {artwork.palette.map((swatch) => (
                      <ColorSwatch
                        key={swatch.hex}
                        swatch={swatch}
                        roleLabel={roleByHex.get(swatch.hex)}
                      />
                    ))}
                  </div>
                </article>
              );
            })}
          </div>
        </Container>
      </section>
    </main>
  );
}
