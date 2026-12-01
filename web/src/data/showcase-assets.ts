import type { CuratedArtwork } from "./curated-artworks";

export interface GameProduct {
  readonly label: string;
  readonly src: string;
  readonly width: number;
  readonly height: number;
  readonly mode: "RGB" | "RGBA";
}

export function getGameProducts({ id, images }: CuratedArtwork): readonly GameProduct[] {
  return [
    { label: "Title Screen", src: images.titleScreen, width: 1920, height: 1080, mode: "RGB" },
    { label: "HUD", src: images.hudScreen, width: 1920, height: 1080, mode: "RGB" },
    { label: "Inventory Card", src: `/images/kit-${id}-card.png`, width: 512, height: 768, mode: "RGBA" },
    { label: "Loading Screen", src: `/images/kit-${id}-loading.png`, width: 1920, height: 1080, mode: "RGB" },
    { label: "Component Atlas", src: `/images/kit-${id}-components.png`, width: 1024, height: 1024, mode: "RGBA" },
  ];
}

export function getKitDownload({ id, variant }: CuratedArtwork): string {
  return `/images/paletteforge_${id}_${variant.toLowerCase()}_kit.zip`;
}
