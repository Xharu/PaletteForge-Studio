import Image from "next/image";
import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";
import { formatShare } from "@/lib/palette-export";

export function ArtToExperienceSection() {
  const specimen = CURATED_ARTWORKS[1]; // CMA 141168 — ATLAS

  return (
    <section className="border-b border-[#353B43] bg-[#101214] py-16 sm:py-20">
      <Container>
        <SectionHeading
          kicker="01 · DEL LIENZO AL MOTOR"
          title="From Art to Experience"
          subtitle="Cada obra recorre cuatro etapas deterministas para convertirse en una interfaz de videojuego legible y fiel a su pigmento original."
        />

        <div className="mt-10 grid gap-6 lg:grid-cols-4">
          {/* Step 01 */}
          <div className="flex flex-col border border-[#353B43] bg-[#191C20] p-4">
            <span className="font-mono text-xs text-[#E5B77C]">
              01 · PINTURA ORIGINAL
            </span>
            <h3 className="mt-1.5 font-display text-xl font-semibold text-[#F1EEE8]">
              Archivo CC0
            </h3>
            <div className="relative mt-4 aspect-[4/3] w-full overflow-hidden border border-[#353B43] bg-[#101214]">
              <Image
                src={specimen.images.painting}
                alt={`Pintura original: ${specimen.title}`}
                fill
                sizes="(min-width: 1280px) 250px, (min-width: 1024px) calc(25vw - 67px), (min-width: 640px) calc(100vw - 100px), calc(100vw - 76px)"
                className="object-contain p-1.5"
              />
            </div>
            <p className="mt-4 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              {specimen.title} ({specimen.year}). Obra sin recortes ni alteraciones
              de color.
            </p>
          </div>

          {/* Step 02 */}
          <div className="flex flex-col border border-[#353B43] bg-[#191C20] p-4">
            <span className="font-mono text-xs text-[#E5B77C]">
              02 · EXTRACCIÓN CROMÁTICA
            </span>
            <h3 className="mt-1.5 font-display text-xl font-semibold text-[#F1EEE8]">
              Cinco muestras reales
            </h3>
            <div className="mt-4 flex flex-1 flex-col justify-center gap-2">
              {specimen.palette.map((swatch) => (
                <div
                  key={swatch.hex}
                  className="flex items-center justify-between border border-[#353B43] bg-[#101214] px-2.5 py-2"
                >
                  <div className="flex items-center gap-2.5">
                    <span
                      className="h-5 w-5 border border-[#353B43]"
                      style={{ backgroundColor: swatch.hex }}
                      aria-hidden="true"
                    />
                    <span className="font-mono text-xs text-[#F1EEE8]">
                      {swatch.hex}
                    </span>
                  </div>
                  <span className="font-mono text-xs text-[#B1B6BF]">
                    {formatShare(swatch.share)}
                  </span>
                </div>
              ))}
            </div>
            <p className="mt-4 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              Agrupación por dominancia cromática y proporciones reales de área.
            </p>
          </div>

          {/* Step 03 */}
          <div className="flex flex-col border border-[#353B43] bg-[#191C20] p-4">
            <span className="font-mono text-xs text-[#E5B77C]">
              03 · SISTEMA VISUAL
            </span>
            <h3 className="mt-1.5 font-display text-xl font-semibold text-[#F1EEE8]">
              Roles y contraste WCAG
            </h3>
            <div className="mt-4 flex flex-1 flex-col justify-center gap-3">
              {(
                [
                  { label: "Dark / Surface", hex: specimen.roles.dark },
                  { label: "Light / Text", hex: specimen.roles.light },
                  { label: "Accent / Ornament", hex: specimen.roles.accent },
                ] as const
              ).map((role) => (
                <div
                  key={role.label}
                  className="border border-[#353B43] bg-[#101214] p-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[11px] uppercase tracking-wider text-[#B1B6BF]">
                      {role.label}
                    </span>
                    <span className="font-mono text-xs text-[#F1EEE8]">
                      {role.hex}
                    </span>
                  </div>
                  <div
                    className="mt-2 h-3 w-full border border-[#353B43]"
                    style={{ backgroundColor: role.hex }}
                  />
                </div>
              ))}
            </div>
            <p className="mt-4 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              Validación de pares BG/FG con contraste textual mínimo de 4.5:1.
            </p>
          </div>

          {/* Step 04 */}
          <div className="flex flex-col border border-[#353B43] bg-[#191C20] p-4">
            <span className="font-mono text-xs text-[#E5B77C]">
              04 · PRODUCTO CREATIVO
            </span>
            <h3 className="mt-1.5 font-display text-xl font-semibold text-[#F1EEE8]">
              Pantalla temática de videojuego
            </h3>
            <div className="relative mt-4 aspect-video w-full overflow-hidden border border-[#353B43] bg-[#101214]">
              <Image
                src={specimen.images.titleScreen}
                alt={`Title Screen ATLAS generado para ${specimen.title}`}
                fill
                unoptimized
                className="object-contain"
              />
            </div>
            <p className="mt-4 font-sans text-xs leading-relaxed text-[#B1B6BF]">
              Renderizado determinista a 1920×1080 sin colores ajenos a la
              pintura original.
            </p>
          </div>
        </div>
      </Container>
    </section>
  );
}
