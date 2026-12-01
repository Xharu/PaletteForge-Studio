"use client";

import Image from "next/image";
import { useState } from "react";
import { ActionIcon } from "@/components/ui/ActionIcon";
import { ImageViewer } from "@/components/ui/ImageViewer";
import { CURATED_ARTWORKS } from "@/data/curated-artworks";
import { getGameProducts, getKitDownload } from "@/data/showcase-assets";

export function GameExperienceViewer() {
  const [collectionIndex, setCollectionIndex] = useState(0);
  const [productIndex, setProductIndex] = useState(0);
  const artwork = CURATED_ARTWORKS[collectionIndex];
  const products = getGameProducts(artwork);
  const product = products[productIndex];
  const title = `${product.label} · ${artwork.variant}`;
  const alt = `${product.label} de ${artwork.universe}, inspirado en ${artwork.title}`;

  return (
    <div className="mt-7 grid gap-6 lg:grid-cols-[minmax(0,17rem)_minmax(0,1fr)] lg:gap-12">
      <div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
          <label className="showcase-field">
            Colección del producto
            <select className="showcase-control" value={collectionIndex} onChange={(event) => setCollectionIndex(Number(event.target.value))}>
              {CURATED_ARTWORKS.map(({ id, variant }, index) => <option key={id} value={index}>{variant}</option>)}
            </select>
          </label>
          <label className="showcase-field">
            Tipo de producto
            <select className="showcase-control" value={productIndex} onChange={(event) => setProductIndex(Number(event.target.value))}>
              {products.map(({ label }, index) => <option key={label} value={index}>{label}</option>)}
            </select>
          </label>
        </div>
        <div className="mt-6 border-t border-[var(--pf-border)] pt-4">
          <a className="showcase-control" href={getKitDownload(artwork)} download aria-label={`Descargar kit ZIP de ${artwork.variant}`}>
            <ActionIcon name="download" />
            Descargar kit ZIP
          </a>
          <p className="mt-2 text-sm text-[var(--pf-muted)]">Incluye carta, pantalla de carga, atlas, manifiesto y créditos.</p>
        </div>
      </div>
      <figure className="min-w-0">
        <div className="relative h-[clamp(15rem,50vw,33rem)] border border-[var(--pf-border)] bg-background">
          <Image src={product.src} alt={alt} fill unoptimized className="object-contain" />
        </div>
        <figcaption className="mb-3 mt-4" aria-live="polite" aria-atomic="true">
          <p className="font-display text-2xl font-semibold">{title}</p>
          <p className="mt-1 font-mono text-sm text-[var(--pf-muted)]">
            {product.width} × {product.height} px · PNG {product.mode} · Strict Mode
          </p>
        </figcaption>
        <ImageViewer src={product.src} title={title} alt={alt} download unoptimized />
      </figure>
    </div>
  );
}
