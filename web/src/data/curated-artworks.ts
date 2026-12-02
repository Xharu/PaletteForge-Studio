export type ArtDirectionVariant = "NOCTURNE" | "ATLAS" | "ORBIT" | "SYNAPSE" | "ELYSIUM";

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
  readonly genre: string;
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
    genre: "Dark Fantasy",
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
    genre: "Adventure & Exploration",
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
    genre: "Science Fiction",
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
  {
    id: 149112,
    variant: "SYNAPSE",
    universe: "SYNAPSE // NEURAL DISTRICT",
    genre: "Cyberpunk & Digital Dystopia",
    directionSummary:
      "Un distrito de viaductos y circuitos. Sus bloques asimétricos y rutas de señal reinterpretan la geometría urbana de Church Street El.",
    accessionNumber: "1977.43",
    title: "Church Street El",
    artist: "Charles Sheeler (American, 1883–1965)",
    year: 1920,
    department: "American Painting and Sculpture",
    culture: "United States",
    license: "CC0",
    roles: { dark: "#211C1D", light: "#DDC5AB", accent: "#503830" },
    palette: [
      { hex: "#211C1D", rgb: [33, 28, 29], share: 0.29602273 },
      { hex: "#503830", rgb: [80, 56, 48], share: 0.20473485 },
      { hex: "#CD9A7F", rgb: [205, 154, 127], share: 0.19450758 },
      { hex: "#816559", rgb: [129, 101, 89], share: 0.15795455 },
      { hex: "#DDC5AB", rgb: [221, 197, 171], share: 0.1467803 },
    ],
    images: {
      painting: "/images/artwork-149112.jpg",
      titleScreen: "/images/theme-149112-title.png",
      hudScreen: "/images/theme-149112-hud.png",
      poster: "/images/poster-149112.png",
      printPoster: "/images/print-149112-synapse.png",
    },
  },
  {
    id: 106088,
    variant: "ELYSIUM",
    universe: "ELYSIUM — BEYOND THE VEIL",
    genre: "Ethereal Fantasy & Surrealism",
    directionSummary:
      "Un mundo contemplativo de arcos lunares, brotes y espacios despejados, construido con los grises del mar de Winslow Homer.",
    accessionNumber: "1924.195",
    title: "Early Morning After a Storm at Sea",
    artist: "Winslow Homer (American, 1836–1910)",
    year: 1900,
    department: "American Painting and Sculpture",
    culture: "United States",
    license: "CC0",
    roles: { dark: "#212120", light: "#B1AEAA", accent: "#858381" },
    palette: [
      { hex: "#858381", rgb: [133, 131, 129], share: 0.31848958 },
      { hex: "#6A6C6A", rgb: [106, 108, 106], share: 0.22057292 },
      { hex: "#B1AEAA", rgb: [177, 174, 170], share: 0.20182292 },
      { hex: "#212120", rgb: [33, 33, 32], share: 0.15208333 },
      { hex: "#454745", rgb: [69, 71, 69], share: 0.10703125 },
    ],
    images: {
      painting: "/images/artwork-106088.jpg",
      titleScreen: "/images/theme-106088-title.png",
      hudScreen: "/images/theme-106088-hud.png",
      poster: "/images/poster-106088.png",
      printPoster: "/images/print-106088-elysium.png",
    },
  },
] as const;
