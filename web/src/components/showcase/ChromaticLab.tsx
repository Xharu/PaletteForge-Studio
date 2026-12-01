"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import { ActionIcon } from "@/components/ui/ActionIcon";
import { ImageViewer } from "@/components/ui/ImageViewer";
import { CURATED_ARTWORKS, type CuratedArtwork } from "@/data/curated-artworks";
import { formatShare, paletteCSS, paletteJSON } from "@/lib/palette-export";
import { ContrastPlayground } from "./ContrastPlayground";

function PaletteInspector({ artwork }: { artwork: CuratedArtwork }) {
  const [status, setStatus] = useState("");
  const [manualCopy, setManualCopy] = useState<string | null>(null);
  const latestCopy = useRef(0);

  async function copy(value: string, confirmation: string) {
    const request = ++latestCopy.current;
    setStatus("");
    setManualCopy(null);

    try {
      await navigator.clipboard.writeText(value);
      if (request === latestCopy.current) setStatus(confirmation);
    } catch {
      if (request === latestCopy.current) {
        setStatus("No se pudo acceder al portapapeles. Puedes copiar el contenido manualmente.");
        setManualCopy(value);
      }
    }
  }

  function downloadPalette() {
    const url = URL.createObjectURL(new Blob([paletteJSON(artwork)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `palette-${artwork.id}-${artwork.variant.toLowerCase()}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <div className="min-w-0">
      <h3 className="font-display text-3xl font-semibold">Paleta de {artwork.variant}</h3>
      <div aria-hidden="true" className="mt-4 flex h-10 overflow-hidden border border-[var(--pf-border)]">
        {artwork.palette.map(({ hex, share }) => (
          <span key={hex} className="basis-0" style={{ flexGrow: share, backgroundColor: hex }} />
        ))}
      </div>

      <ul className="mt-3 divide-y divide-[var(--pf-border)]">
        {artwork.palette.map(({ hex, rgb, share }) => {
          const roles = Object.entries(artwork.roles)
            .filter(([, value]) => value === hex)
            .map(([role]) => role);
          return (
            <li key={hex} className="flex items-center gap-3 py-2">
              <span aria-hidden="true" className="size-7 shrink-0 border border-[var(--pf-border)]" style={{ backgroundColor: hex }} />
              <div className="min-w-0 grow">
                <p className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5 font-mono text-sm">
                  <span>{hex}</span>
                  <span>{formatShare(share)}</span>
                </p>
                <p className="font-mono text-xs text-[var(--pf-muted)]">
                  RGB {rgb.join(", ")}{roles.length > 0 && ` · ${roles.join(", ")}`}
                </p>
              </div>
              <button type="button" className="showcase-control" aria-label={`Copiar ${hex}`} onClick={() => void copy(hex, `Color ${hex} copiado.`)}>
                <ActionIcon name="copy" />
                Copiar
              </button>
            </li>
          );
        })}
      </ul>

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="showcase-control" onClick={() => void copy(artwork.palette.map(({ hex }) => hex).join(", "), "Paleta HEX copiada.")}>
          <ActionIcon name="copy" />
          Copiar paleta HEX
        </button>
        <button type="button" className="showcase-control" onClick={() => void copy(paletteCSS(artwork), "Variables CSS copiadas.")}>
          <ActionIcon name="copy" />
          Copiar variables CSS
        </button>
        <button type="button" className="showcase-control" onClick={downloadPalette}>
          <ActionIcon name="download" />
          Exportar JSON
        </button>
      </div>
      <p role="status" className="mt-3 min-h-5 text-sm text-[var(--pf-primary)]">{status}</p>
      {manualCopy !== null && (
        <label className="showcase-field mt-2">
          Contenido para copiar
          <textarea className="showcase-control font-mono" rows={4} readOnly value={manualCopy} onFocus={(event) => event.currentTarget.select()} />
        </label>
      )}
    </div>
  );
}

export function ChromaticLab() {
  const [index, setIndex] = useState(0);
  const artwork = CURATED_ARTWORKS[index];
  const alt = `Pintura de ${artwork.artist}: ${artwork.title}`;

  return (
    <>
      <label className="showcase-field mt-6 max-w-64">
        Colección cromática
        <select className="showcase-control" value={index} onChange={(event) => setIndex(Number(event.target.value))}>
          {CURATED_ARTWORKS.map(({ id, variant }, position) => <option key={id} value={position}>{variant}</option>)}
        </select>
      </label>

      <div className="mt-7 grid gap-8 lg:grid-cols-2 lg:gap-12">
        <figure className="min-w-0">
          <div className="relative aspect-[4/3] border border-[var(--pf-border)] bg-background">
            <Image src={artwork.images.painting} alt={alt} fill sizes="(min-width: 1280px) 584px, (min-width: 1024px) calc(50vw - 56px), (min-width: 640px) calc(100vw - 64px), calc(100vw - 40px)" className="object-contain" />
          </div>
          <figcaption className="mb-3 mt-4">
            <p className="font-display text-2xl font-semibold">{artwork.title}</p>
            <p className="mt-1 text-sm text-[var(--pf-muted)]">{artwork.artist} · {artwork.year} · {artwork.culture}</p>
            <p className="mt-1 font-mono text-xs text-[var(--pf-muted)]">
              Cleveland Museum of Art · Acc. {artwork.accessionNumber} · {artwork.license}
            </p>
          </figcaption>
          <ImageViewer src={artwork.images.painting} title={artwork.title} alt={alt} />
        </figure>

        <PaletteInspector key={artwork.id} artwork={artwork} />
      </div>

      <ContrastPlayground key={artwork.id} artwork={artwork} />
    </>
  );
}
