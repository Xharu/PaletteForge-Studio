import Image from "next/image";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { ImageViewer } from "@/components/ui/ImageViewer";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";

export function PrintCollectionSection() {
  return (
    <section
      id="print-collection"
      tabIndex={-1}
      className="border-b border-[#353B43] bg-[#191C20] py-16 sm:py-24"
    >
      <Container>
        <SectionHeading
          kicker="03 · EDICIÓN EDITORIAL IMPRESA"
          title="Print Collection"
          subtitle="Láminas editoriales A4 verticales (2480×3508 px, metadatos de 300 DPI) con composiciones diferenciadas para cada dirección artística."
        />

        <div className="mt-12 grid gap-8 md:grid-cols-3">
          {CURATED_ARTWORKS.map((artwork) => (
            <figure
              key={artwork.id}
              className="flex flex-col border border-[#353B43] bg-[#101214] p-4"
            >
              <div className="relative aspect-[2480/3508] w-full overflow-hidden border border-[#353B43] bg-[#191C20]">
                <Image
                  src={artwork.images.printPoster}
                  alt={`Poster editorial A4 ${artwork.variant} para ${artwork.title}`}
                  fill
                  sizes="(min-width: 1280px) 348px, (min-width: 768px) calc(33.33vw - 78px), (min-width: 640px) calc(100vw - 100px), calc(100vw - 76px)"
                  className="object-contain transition-transform duration-300 hover:scale-[1.015] motion-reduce:transition-none motion-reduce:hover:scale-100"
                />
              </div>
              <figcaption className="mt-4 border-t border-[#353B43] pt-3">
                <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#E5B77C]">
                  {artwork.variant} · A4 2480×3508 PX · 300 DPI
                </p>
                <p className="mt-1 font-display text-xl font-semibold text-[#F1EEE8]">
                  {artwork.title}
                </p>
                <p className="mt-0.5 font-sans text-xs text-[#B1B6BF]">
                  {artwork.artist} · ACC. {artwork.accessionNumber}
                </p>
                <div className="mt-4">
                  <ImageViewer
                    src={artwork.images.printPoster}
                    title={`Poster A4 · ${artwork.variant}`}
                    alt={`Poster editorial A4 ${artwork.variant} para ${artwork.title}`}
                    download
                  />
                </div>
              </figcaption>
            </figure>
          ))}
        </div>
      </Container>
    </section>
  );
}
