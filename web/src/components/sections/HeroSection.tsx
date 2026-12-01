import Image from "next/image";
import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";
import { formatShare } from "@/lib/palette-export";
import { EXTERNAL_URLS } from "@/lib/tokens";

export function HeroSection() {
  const heroArtwork = CURATED_ARTWORKS[0]; // CMA 112626 — NOCTURNE

  return (
    <section className="relative border-b border-[#353B43] bg-[#101214] py-14 sm:py-20 lg:py-24">
      <Container>
        <div className="grid items-center gap-12 lg:grid-cols-12 lg:gap-10">
          {/* Left column: editorial narrative & CTAs */}
          <div className="lg:col-span-6">
            <div className="flex items-center gap-3">
              <span className="h-px w-8 bg-[#E5B77C]" aria-hidden="true" />
              <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#E5B77C]">
                From museum to game-ready color
              </p>
            </div>

            <h1 className="mt-5 font-display text-5xl font-semibold leading-[1.03] tracking-tight text-[#F1EEE8] sm:text-6xl lg:text-7xl">
              Del arte nacen nuevos mundos.
            </h1>

            <p className="mt-6 max-w-xl font-heading text-base leading-relaxed text-[#B1B6BF] sm:text-lg">
              Transformamos siglos de pintura en experiencias visuales para una
              nueva generación de creadores.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Button
                href={EXTERNAL_URLS.studio}
                external
                variant="primary"
                size="md"
              >
                Launch Studio
              </Button>
              <Button
                href="#creative-collections"
                variant="secondary"
                size="md"
              >
                Explorar colección
              </Button>
            </div>

            <div className="mt-10 border-t border-[#353B43] pt-5">
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#B1B6BF]">
                Obra inaugural · CMA {heroArtwork.id} ·{" "}
                <span className="text-[#F1EEE8]">{heroArtwork.license}</span>
              </p>
              <p className="mt-1 font-sans text-xs text-[#B1B6BF]">
                {heroArtwork.title} — {heroArtwork.artist} ({heroArtwork.year})
              </p>
            </div>
          </div>

          {/* Right column: framed museum painting + proportional 5-color strip */}
          <div className="min-w-0 lg:col-span-6">
            <div className="relative border border-[#353B43] bg-[#191C20] p-4 sm:p-5">
              {/* Top museum index bar */}
              <div className="mb-3 flex items-center justify-between gap-2 border-b border-[#353B43] pb-2.5">
                <span className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#E5B77C]">
                  {heroArtwork.variant} · {heroArtwork.universe}
                </span>
                <span className="font-mono text-[11px] text-[#B1B6BF]">
                  ACC. {heroArtwork.accessionNumber}
                </span>
              </div>

              {/* Painting frame preserving full aspect ratio */}
              <div className="relative aspect-[4/3] w-full overflow-hidden border border-[#353B43] bg-[#101214]">
                <Image
                  src={heroArtwork.images.painting}
                  alt={`${heroArtwork.title} de ${heroArtwork.artist}`}
                  fill
                  loading="eager"
                  fetchPriority="high"
                  sizes="(min-width: 1280px) 544px, (min-width: 1024px) calc(50vw - 94px), (min-width: 640px) calc(100vw - 108px), calc(100vw - 76px)"
                  className="object-contain p-2 transition-transform duration-500 hover:scale-[1.015] motion-reduce:transition-none motion-reduce:hover:scale-100"
                />
              </div>

              {/* Proportional 5-color strip */}
              <div className="mt-4">
                <div
                  className="flex h-6 w-full overflow-hidden rounded-[2px] border border-[#353B43]"
                  role="img"
                  aria-label="Franja proporcional de los cinco colores extraídos"
                >
                  {heroArtwork.palette.map((swatch) => (
                    <div
                      key={swatch.hex}
                      title={`${swatch.hex} (${formatShare(swatch.share)})`}
                      style={{
                        width: `${swatch.share * 100}%`,
                        backgroundColor: swatch.hex,
                      }}
                    />
                  ))}
                </div>

                <div className="mt-3 grid grid-cols-5 gap-1.5">
                  {heroArtwork.palette.map((swatch) => (
                    <div key={swatch.hex} className="font-mono text-[10px]">
                      <span className="block text-[#F1EEE8]">{swatch.hex}</span>
                      <span className="block text-[#B1B6BF]">
                        {formatShare(swatch.share)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </Container>
    </section>
  );
}
