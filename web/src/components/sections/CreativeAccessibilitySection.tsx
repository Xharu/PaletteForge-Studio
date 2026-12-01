import { Container } from "@/components/ui/Container";
import { SectionHeading } from "@/components/ui/SectionHeading";

export function CreativeAccessibilitySection() {
  return (
    <section
      id="accessibility"
      className="border-b border-[#353B43] bg-[#191C20] py-16 sm:py-20"
    >
      <Container>
        <SectionHeading
          kicker="05 · ACCESIBILIDAD CREATIVA"
          title="Strict Academic Mode & Flexible Creative Mode"
          subtitle="Dos modos de generación que combinan la fidelidad cromática con el umbral de contraste WCAG AA para texto normal."
        />

        <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* Strict Mode */}
          <div className="border border-[#353B43] bg-[#101214] p-6 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#353B43] pb-4">
              <span className="font-mono text-xs uppercase tracking-[0.16em] text-[#E5B77C]">
                MODO PREDETERMINADO
              </span>
              <span className="border border-[#353B43] bg-[#191C20] px-2.5 py-0.5 font-mono text-[11px] text-[#F1EEE8]">
                mode=strict
              </span>
            </div>
            <h3 className="mt-4 font-display text-2xl font-semibold text-[#F1EEE8]">
              Strict — Academic Mode
            </h3>
            <p className="mt-2.5 font-sans text-sm leading-relaxed text-[#B1B6BF]">
              Utiliza exclusivamente los cinco colores exactos extraídos de la
              pintura. Si ningún par interno alcanza contraste ≥ 4.5:1 (como en
              obras de tonos medios homogéneos), el sistema rechaza la
              generación con error explícito{" "}
              <code className="wrap-anywhere font-mono text-xs text-[#F1EEE8]">
                PALETTE_CONTRAST_UNAVAILABLE
              </code>
              .
            </p>
            <div className="mt-6 flex items-center gap-2 border border-[#353B43] bg-[#191C20] p-3">
              {["#2C2621", "#46352C", "#635044", "#887968", "#BFB19C"].map(
                (hex) => (
                  <div
                    key={hex}
                    className="h-7 flex-1 border border-[#353B43]"
                    style={{ backgroundColor: hex }}
                    title={hex}
                  />
                )
              )}
              <span className="ml-2 font-mono text-[11px] text-[#B1B6BF]">
                5 colores exactos
              </span>
            </div>
          </div>

          {/* Flexible Mode */}
          <div className="border border-[#353B43] bg-[#101214] p-6 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#353B43] pb-4">
              <span className="font-mono text-xs uppercase tracking-[0.16em] text-[#E5B77C]">
                MODO CREATIVO RETROCOMPATIBLE
              </span>
              <span className="border border-[#E5B77C] bg-[#191C20] px-2.5 py-0.5 font-mono text-[11px] text-[#E5B77C]">
                mode=flexible
              </span>
            </div>
            <h3 className="mt-4 font-display text-2xl font-semibold text-[#F1EEE8]">
              Flexible — Creative Mode
            </h3>
            <p className="mt-2.5 font-sans text-sm leading-relaxed text-[#B1B6BF]">
              Conserva intactos los cinco colores originales en superficies,
              marcos y ornamentos, e incorpora negro (
              <code className="font-mono text-xs text-[#F1EEE8]">#000000</code>
              ) y/o blanco (
              <code className="font-mono text-xs text-[#F1EEE8]">#FFFFFF</code>
              ) auxiliares únicamente en los textos que lo requieran para
              alcanzar ≥ 4.5:1, registrando la auditoría en{" "}
              <code className="font-mono text-xs text-[#F1EEE8]">
                manifest.json
              </code>
              .
            </p>
            <div className="mt-6 flex items-center gap-2 border border-[#353B43] bg-[#191C20] p-3">
              {["#6E655F", "#7D736B", "#8B8077", "#5C544E", "#9B8F85"].map(
                (hex) => (
                  <div
                    key={hex}
                    className="h-7 flex-1 border border-[#353B43]"
                    style={{ backgroundColor: hex }}
                    title={hex}
                  />
                )
              )}
              <span className="px-1 font-mono text-xs text-[#B1B6BF]">+</span>
              <div
                className="h-7 w-7 border border-[#353B43]"
                style={{ backgroundColor: "#FFFFFF" }}
                title="#FFFFFF (auxiliar texto)"
              />
              <div
                className="h-7 w-7 border border-[#353B43]"
                style={{ backgroundColor: "#000000" }}
                title="#000000 (auxiliar texto)"
              />
            </div>
          </div>
        </div>
      </Container>
    </section>
  );
}
