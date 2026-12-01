import type { CuratedArtwork } from "../data/curated-artworks";

const displayPercentage = new Intl.NumberFormat("es", {
  style: "percent",
  maximumFractionDigits: 2,
});

export function formatShare(share: number): string {
  return displayPercentage.format(share);
}

export function sharePercentage(share: number): string {
  // The source stores shares to at most eight decimal places.
  return (share * 100).toFixed(6).replace(/\.?0+$/, "") + "%";
}

export function paletteJSON(artwork: CuratedArtwork): string {
  return JSON.stringify({
    id: artwork.id,
    accession_number: artwork.accessionNumber,
    title: artwork.title,
    artist: artwork.artist,
    creation_date_earliest: artwork.year,
    department: artwork.department,
    culture: artwork.culture,
    license: artwork.license,
    palette: artwork.palette,
    roles: artwork.roles,
  }, null, 2);
}

export function paletteCSS(artwork: CuratedArtwork): string {
  const colors = artwork.palette.flatMap(({ hex, share }, index) => [
    `  --palette-${index + 1}: ${hex};`,
    `  --palette-${index + 1}-share: ${sharePercentage(share)};`,
  ]);
  const roles = Object.entries(artwork.roles).map(
    ([role, hex]) => `  --palette-${role}: ${hex};`,
  );
  return [":root {", ...colors, ...roles, "}"].join("\n");
}
