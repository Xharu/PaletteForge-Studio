"use client";

import { useState } from "react";
import type { CuratedArtwork } from "@/data/curated-artworks";
import { evaluateContrast } from "@/lib/contrast";

const AUXILIARY_TEXT = [
  { hex: "#FFFFFF", rgb: [255, 255, 255] },
  { hex: "#000000", rgb: [0, 0, 0] },
] as const;

function ContrastStatus({ level, threshold, passes }: { level: "AA" | "AAA"; threshold: string; passes: boolean }) {
  return (
    <li className="flex items-center gap-2 rounded-sm border border-[var(--pf-muted)] px-2.5 py-1.5 text-sm">
      <span aria-hidden="true" className="font-mono text-[var(--pf-primary)]">{passes ? "✓" : "×"}</span>
      <span><strong>{level}</strong> ({threshold}) · {passes ? "Cumple" : "No cumple"}</span>
    </li>
  );
}

export function ContrastPlayground({ artwork }: { artwork: CuratedArtwork }) {
  const [flexible, setFlexible] = useState(false);
  const [background, setBackground] = useState(artwork.roles.dark);
  const [text, setText] = useState(artwork.roles.light);
  const textOptions = flexible ? [...artwork.palette, ...AUXILIARY_TEXT] : artwork.palette;
  const backgroundColor = artwork.palette.find(({ hex }) => hex === background)!;
  const textColor = textOptions.find(({ hex }) => hex === text)!;
  const { ratio, aa, aaa } = evaluateContrast(backgroundColor.rgb, textColor.rgb);

  return (
    <section aria-labelledby="contrast-playground" className="mt-14 border-t border-[var(--pf-border)] pt-8">
      <h3 id="contrast-playground" className="font-display text-3xl font-semibold">Contrast Playground</h3>
      <p className="mt-2 max-w-2xl text-[var(--pf-muted)]">
        Prueba los colores de {artwork.variant} en una simulación local. Flexible Mode añade blanco y negro únicamente para el texto. El botón de muestra es decorativo.
      </p>
      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <div className="min-w-0">
          <div className="grid gap-3 sm:grid-cols-3 md:grid-cols-2 xl:grid-cols-3">
            <label className="showcase-field">
              Modo
              <select
                className="showcase-control"
                value={flexible ? "flexible" : "strict"}
                onChange={(event) => {
                  const nextFlexible = event.target.value === "flexible";
                  if (!nextFlexible && !artwork.palette.some(({ hex }) => hex === text)) {
                    setText(artwork.roles.light);
                  }
                  setFlexible(nextFlexible);
                }}
              >
                <option value="strict">Strict Mode</option>
                <option value="flexible">Flexible Mode</option>
              </select>
            </label>
            <label className="showcase-field">
              Fondo
              <select className="showcase-control" value={background} onChange={(event) => setBackground(event.target.value)}>
                {artwork.palette.map(({ hex }) => <option key={hex}>{hex}</option>)}
              </select>
            </label>
            <label className="showcase-field">
              Texto
              <select className="showcase-control" value={text} onChange={(event) => setText(event.target.value)}>
                {textOptions.map(({ hex }, index) => (
                  <option key={hex} value={hex}>
                    {hex}{index >= artwork.palette.length ? " (aux.)" : ""}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div role="status" aria-atomic="true" className="mt-5 border-t border-[var(--pf-border)] pt-4">
            <p className="font-mono text-2xl text-[var(--pf-primary)]">Contraste {ratio.toFixed(3)}:1</p>
            <ul className="mt-2 flex flex-wrap gap-2">
              <ContrastStatus level="AA" threshold="4.5:1" passes={aa} />
              <ContrastStatus level="AAA" threshold="7:1" passes={aaa} />
            </ul>
          </div>
          <p className="mt-2 text-sm text-[var(--pf-muted)]">Umbrales para texto normal, evaluados antes de redondear.</p>
        </div>
        <div aria-hidden="true" className="border border-[var(--pf-border)] p-5 sm:p-7" style={{ backgroundColor: background, color: text }}>
          <p className="font-display text-3xl font-semibold">{artwork.universe}</p>
          <p className="mt-2">Explora un mundo inspirado en los colores de esta obra.</p>
          <span className="mt-5 inline-flex border border-current px-4 py-2 font-heading">Explorar mundo</span>
          <p className="mt-2 text-sm">Botón de muestra</p>
        </div>
      </div>
    </section>
  );
}
