import Image from "next/image";
import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { CURATED_ARTWORKS, type CuratedArtwork } from "@/data/curated-artworks";
import { formatShare } from "@/lib/palette-export";
import { EXTERNAL_URLS } from "@/lib/tokens";

interface ChapterTheme {
  readonly number: string;
  readonly genre: string;
  readonly surfaceHex: string;
  readonly borderHex: string;
  readonly textHex: string;
  readonly mutedHex: string;
  readonly accentHex: string;
  readonly layout: "ceremonial" | "cartographic" | "modular";
}

const CHAPTER_THEMES: Record<CuratedArtwork["variant"], ChapterTheme> = {
  NOCTURNE: {
    number: "COLECCIÓN 01",
    genre: "Dark Fantasy",
    surfaceHex: "#2C2621",
    borderHex: "#635044",
    textHex: "#F1EEE8",
    mutedHex: "#BFB19C",
    accentHex: "#BFB19C",
    layout: "ceremonial",
  },
  ATLAS: {
    number: "COLECCIÓN 02",
    genre: "Exploration",
    surfaceHex: "#313935",
    borderHex: "#677362",
    textHex: "#F1EEE8",
    mutedHex: "#D1DACF",
    accentHex: "#A5C1C1",
    layout: "cartographic",
  },
  ORBIT: {
    number: "COLECCIÓN 03",
    genre: "Science Fiction",
    surfaceHex: "#1F1F20",
    borderHex: "#5D636B",
    textHex: "#F1EEE8",
    mutedHex: "#D6D9D6",
    accentHex: "#D6D9D6",
    layout: "modular",
  },
};

export function CreativeCollectionsSection() {
  return (
    <section
      id="creative-collections"
      tabIndex={-1}
      className="border-b border-[#353B43] bg-[#101214] py-16 sm:py-24"
    >
      <Container>
        <SectionHeading
          kicker="02 · DIRECCIONES ARTÍSTICAS"
          title="Creative Collections"
          subtitle="Tres capítulos curados que adoptan la atmósfera cromática de su pintura original para dar vida a géneros de videojuego diferenciados."
        />

        <div className="mt-12 flex flex-col gap-14">
          {CURATED_ARTWORKS.map((artwork) => {
            const theme = CHAPTER_THEMES[artwork.variant];
            const isCartographic = theme.layout === "cartographic";

            return (
              <article
                key={artwork.id}
                style={{
                  backgroundColor: theme.surfaceHex,
                  borderColor: theme.borderHex,
                  color: theme.textHex,
                }}
                className="border p-6 sm:p-8 lg:p-10"
              >
                {/* Chapter Header */}
                <div
                  style={{ borderColor: theme.borderHex }}
                  className="flex flex-wrap items-end justify-between gap-4 border-b pb-5"
                >
                  <div>
                    <p
                      style={{ color: theme.accentHex }}
                      className="font-mono text-xs uppercase tracking-[0.18em]"
                    >
                      {theme.number} · {artwork.variant} — {theme.genre}
                    </p>
                    <h3 className="mt-2 font-display text-3xl font-semibold sm:text-4xl">
                      {artwork.universe}
                    </h3>
                  </div>
                  <div className="text-left sm:text-right">
                    <p
                      style={{ color: theme.mutedHex }}
                      className="font-mono text-xs"
                    >
                      CMA {artwork.id} · ACC. {artwork.accessionNumber} ·{" "}
                      {artwork.license}
                    </p>
                    <p
                      style={{ color: theme.textHex }}
                      className="mt-0.5 font-sans text-sm font-medium"
                    >
                      {artwork.title}
                    </p>
                    <p
                      style={{ color: theme.mutedHex }}
                      className="font-sans text-xs"
                    >
                      {artwork.artist} ({artwork.year})
                    </p>
                  </div>
                </div>

                {/* Alternating layout per artistic direction */}
                <div className="mt-8 grid gap-8 lg:grid-cols-12">
                  {/* Original painting + narrative + palette */}
                  <div
                    className={`flex flex-col justify-between gap-6 lg:col-span-5 ${
                      isCartographic ? "lg:order-2" : "lg:order-1"
                    }`}
                  >
                    <div
                      style={{ borderColor: theme.borderHex }}
                      className="border bg-[#101214] p-3"
                    >
                      <div className="relative aspect-[4/3] w-full">
                        <Image
                          src={artwork.images.painting}
                          alt={`Pintura original: ${artwork.title}`}
                          fill
                          sizes="(min-width: 1280px) 428px, (min-width: 1024px) calc(41.67vw - 106px), (min-width: 640px) calc(100vw - 156px), calc(100vw - 116px)"
                          className="object-contain"
                        />
                      </div>
                    </div>

                    <div>
                      <p
                        style={{ color: theme.mutedHex }}
                        className="font-heading text-sm leading-relaxed"
                      >
                        {artwork.directionSummary}
                      </p>

                      {/* 5-color strip & HEX list */}
                      <div
                        style={{ borderColor: theme.borderHex }}
                        className="mt-4 flex h-5 w-full overflow-hidden border"
                      >
                        {artwork.palette.map((swatch) => (
                          <div
                            key={swatch.hex}
                            style={{
                              width: `${swatch.share * 100}%`,
                              backgroundColor: swatch.hex,
                            }}
                          />
                        ))}
                      </div>
                      <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 font-mono text-[11px]">
                        {artwork.palette.map((swatch) => (
                          <span
                            key={swatch.hex}
                            style={{ color: theme.mutedHex }}
                          >
                            {swatch.hex} ({formatShare(swatch.share)})
                          </span>
                        ))}
                      </div>
                    </div>

                    <div>
                      <Button
                        href={EXTERNAL_URLS.studio}
                        external
                        variant="primary"
                        size="sm"
                      >
                        Abrir {artwork.variant} en Studio
                      </Button>
                    </div>
                  </div>

                  {/* Game outputs: Title Screen + HUD */}
                  <div
                    className={`grid gap-5 lg:col-span-7 ${
                      isCartographic ? "lg:order-1" : "lg:order-2"
                    }`}
                  >
                    <div
                      style={{ borderColor: theme.borderHex }}
                      className="border bg-[#101214] p-3"
                    >
                      <div className="relative aspect-video w-full">
                        <Image
                          src={artwork.images.titleScreen}
                          alt={`Title Screen ${artwork.variant} para ${artwork.title}`}
                          fill
                          unoptimized
                          className="object-contain"
                        />
                      </div>
                      <p
                        style={{ color: theme.mutedHex }}
                        className="mt-2 font-mono text-[11px]"
                      >
                        TITLE SCREEN (1920×1080) · 5 COLORES EXACTOS
                      </p>
                    </div>

                    <div
                      style={{ borderColor: theme.borderHex }}
                      className="border bg-[#101214] p-3"
                    >
                      <div className="relative aspect-video w-full">
                        <Image
                          src={artwork.images.hudScreen}
                          alt={`HUD ${artwork.variant} para ${artwork.title}`}
                          fill
                          unoptimized
                          className="object-contain"
                        />
                      </div>
                      <p
                        style={{ color: theme.mutedHex }}
                        className="mt-2 font-mono text-[11px]"
                      >
                        IN-GAME HUD (1920×1080) · CONTRASTE VERIFICADO ≥ 4.5:1
                      </p>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </Container>
    </section>
  );
}
