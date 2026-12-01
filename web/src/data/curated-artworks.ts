export type ArtDirectionVariant = "NOCTURNE" | "ATLAS" | "ORBIT";

export interface PaletteSwatch {
  readonly hex: string;
  readonly rgb: readonly [number, number, number];
  readonly share: number;
}

export interface PaletteRoles {
  readonly dark: string;
  readonly light: string;
  readonly accent: string;
}

export interface CuratedArtwork {
  readonly id: number;
  readonly variant: ArtDirectionVariant;
  readonly universe: string;
  readonly directionSummary: string;
  readonly accessionNumber: string;
  readonly title: string;
  readonly artist: string;
  readonly year: number;
  readonly department: string;
  readonly culture: string;
  readonly license: "CC0";
  readonly roles: PaletteRoles;
  readonly palette: readonly PaletteSwatch[];
  readonly images: {
    readonly painting: string;
    readonly titleScreen: string;
    readonly hudScreen: string;
    readonly poster: string;
    readonly printPoster: string;
  };
}

export const CURATED_ARTWORKS: readonly CuratedArtwork[] = [
  {
    id: 112626,
    variant: "NOCTURNE",
    universe: "VESPERA: NOCTURNE",
    directionSummary:
      "Fantasía oscura, arquitectura gótica y claroscuro barroco sobre tonos tierra profundos.",
    accessionNumber: "1931.245",
    title: "The Supper at Emmaus",
    artist: "Giovanni Battista Piazzetta (Italian, 1682–1754)",
    year: 1715,
    department: "European Painting and Sculpture",
    culture: "Italy",
    license: "CC0",
    roles: {
      dark: "#2C2621",
      light: "#BFB19C",
      accent: "#46352C",
    },
    palette: [
      { hex: "#2C2621", rgb: [44, 38, 33], share: 0.66516393 },
      { hex: "#46352C", rgb: [70, 53, 44], share: 0.20266393 },
      { hex: "#635044", rgb: [99, 80, 68], share: 0.06004098 },
      { hex: "#887968", rgb: [136, 121, 104], share: 0.05163934 },
      { hex: "#BFB19C", rgb: [191, 177, 156], share: 0.0204918 },
    ],
    images: {
      painting: "/images/artwork-112626.jpg",
      titleScreen: "/images/theme-112626-title.png",
      hudScreen: "/images/theme-112626-hud.png",
      poster: "/images/poster-112626.png",
      printPoster: "/images/print-112626-nocturne.png",
    },
  },
  {
    id: 141168,
    variant: "ATLAS",
    universe: "HORIZON ATLAS",
    directionSummary:
      "Exploración alpina, naturaleza y cartografía topográfica sobre verdes minerales y bruma.",
    accessionNumber: "1964.420",
    title: "Panoramic View of the Alps, Les Dents du Midi",
    artist: "Gustave Courbet (French, 1819–1877)",
    year: 1877,
    department: "Modern European Painting and Sculpture",
    culture: "France",
    license: "CC0",
    roles: {
      dark: "#313935",
      light: "#D1DACF",
      accent: "#445047",
    },
    palette: [
      { hex: "#313935", rgb: [49, 57, 53], share: 0.33530702 },
      { hex: "#445047", rgb: [68, 80, 71], share: 0.19254386 },
      { hex: "#D1DACF", rgb: [209, 218, 207], share: 0.18179825 },
      { hex: "#A5C1C1", rgb: [165, 193, 193], share: 0.17280702 },
      { hex: "#677362", rgb: [103, 115, 98], share: 0.11754386 },
    ],
    images: {
      painting: "/images/artwork-141168.jpg",
      titleScreen: "/images/theme-141168-title.png",
      hudScreen: "/images/theme-141168-hud.png",
      poster: "/images/poster-141168.png",
      printPoster: "/images/print-141168-atlas.png",
    },
  },
  {
    id: 135420,
    variant: "ORBIT",
    universe: "ORBIT // VECTOR 09",
    directionSummary:
      "Ciencia ficción minimalista, telemetría y geometría orbital en alto contraste acromático.",
    accessionNumber: "1958.42",
    title: "Morning Glory with Black",
    artist: "Georgia O'Keeffe (American, 1887–1986)",
    year: 1926,
    department: "American Painting and Sculpture",
    culture: "United States",
    license: "CC0",
    roles: {
      dark: "#1F1F20",
      light: "#D6D9D6",
      accent: "#5D636B",
    },
    palette: [
      { hex: "#D6D9D6", rgb: [214, 217, 214], share: 0.38789062 },
      { hex: "#C4C9C7", rgb: [196, 201, 199], share: 0.33619792 },
      { hex: "#B2B9B8", rgb: [178, 185, 184], share: 0.16419271 },
      { hex: "#1F1F20", rgb: [31, 31, 32], share: 0.09166667 },
      { hex: "#5D636B", rgb: [93, 99, 107], share: 0.02005208 },
    ],
    images: {
      painting: "/images/artwork-135420.jpg",
      titleScreen: "/images/theme-135420-title.png",
      hudScreen: "/images/theme-135420-hud.png",
      poster: "/images/poster-135420.png",
      printPoster: "/images/print-135420-orbit.png",
    },
  },
] as const;
