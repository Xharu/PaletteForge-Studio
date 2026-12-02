"use client";

import Image from "next/image";
import { useState } from "react";
import { REFERENCE_EXAMPLES, REFERENCE_LEVELS, referenceImage } from "@/data/reference-examples";

export function ReferenceComparison() {
  const [referenceIndex, setReferenceIndex] = useState(0);
  const [level, setLevel] = useState<(typeof REFERENCE_LEVELS)[number]>(REFERENCE_LEVELS[0]);
  const reference = REFERENCE_EXAMPLES[referenceIndex];
  const output = reference.outputs[level.id];

  return (
    <div className="mt-8 border border-[var(--pf-border)] bg-background p-4 sm:p-6 lg:p-8">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[var(--pf-border)] pb-4">
        <h3 className="font-display text-2xl font-semibold sm:text-3xl">Del color a la composición</h3>
        <p id="demo-description" className="text-sm text-[var(--pf-muted)]">Demostración con resultados precomputados</p>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[minmax(0,12rem)_minmax(0,1fr)]">
        <label className="showcase-field">
          Referencia de ejemplo
          <select className="showcase-control" value={referenceIndex}
            onChange={(event) => setReferenceIndex(Number(event.target.value))}>
            {REFERENCE_EXAMPLES.map((entry, index) => <option key={entry.id} value={index}>{entry.label}</option>)}
          </select>
        </label>
        <fieldset className="min-w-0" aria-describedby="demo-description">
          <legend className="mb-1.5 text-sm text-[var(--pf-muted)]">Nivel de adaptación</legend>
          <div className="grid gap-2 sm:grid-cols-3">
            {REFERENCE_LEVELS.map((entry) => (
              <label key={entry.id} className="relative flex min-w-0">
                <input
                  type="radio" name="reference-level" value={entry.id}
                  checked={level.id === entry.id} onChange={() => setLevel(entry)}
                  className="sr-only"
                />
                <span className="showcase-control reference-level">
                  {entry.label}
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      </div>

      <div className="mt-6 grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,2.1fr)] lg:gap-8">
        <figure className="min-w-0">
          <div className="relative mx-auto aspect-[4/3] w-full max-w-sm border border-[var(--pf-border)] bg-[var(--pf-surface)] lg:max-w-none">
            <Image src={referenceImage(reference.id)} alt={reference.alt} fill unoptimized className="object-contain" />
          </div>
          <figcaption className="mt-3">
            <p className="font-heading text-sm">{reference.label} · Referencia sintética</p>
            <div aria-hidden="true" className="mt-3 flex h-4 overflow-hidden border border-[var(--pf-border)]">
              {reference.palette.map(({ hex, share }) => (
                <span key={hex} className="basis-0" style={{ flexGrow: share, backgroundColor: hex }} />
              ))}
            </div>
            <ul aria-label="Paleta de la referencia" className="mt-2 flex flex-wrap gap-x-3 gap-y-1 font-mono text-xs text-[var(--pf-muted)]">
              {reference.palette.map(({ hex }) => <li key={hex}>{hex}</li>)}
            </ul>
          </figcaption>
        </figure>
        <figure className="min-w-0">
          <div className="relative aspect-video border border-[var(--pf-border)] bg-[var(--pf-surface)]">
            <Image src={output.src} alt={output.alt} fill unoptimized className="object-contain" />
          </div>
          <figcaption aria-live="polite" aria-atomic="true" className="mt-3">
            <span className="sr-only">{reference.label} · {level.label} · </span>
            <p className="font-heading text-sm">{reference.theme} · {output.strategy}</p>
            <p className="mt-1 text-sm text-[var(--pf-muted)]">{level.description}</p>
          </figcaption>
        </figure>
      </div>
    </div>
  );
}
