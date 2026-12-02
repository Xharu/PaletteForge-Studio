/**
 * Centralized design tokens and configurable external URLs for Palette Forge Studio.
 * Matches DESIGN_SYSTEM.md and design/tokens.json.
 */

export const STUDIO_TOKENS = {
  colors: {
    canvas: "#101214",
    surface: "#191C20",
    surfaceRaised: "#24282D",
    border: "#353B43",
    primary: "#E5B77C",
    primaryText: "#101214",
    text: "#F1EEE8",
    muted: "#B1B6BF",
  },
} as const;

export const EXTERNAL_URLS = {
  studio:
    process.env.NEXT_PUBLIC_STUDIO_URL?.trim() ||
    "https://paletteforge-studio.streamlit.app/",
  apiBase:
    process.env.NEXT_PUBLIC_API_URL?.trim() ||
    "https://paletteforge-api.onrender.com",
  swaggerDocs:
    process.env.NEXT_PUBLIC_SWAGGER_URL?.trim() ||
    "https://paletteforge-api.onrender.com/docs",
  github:
    process.env.NEXT_PUBLIC_GITHUB_URL?.trim() ||
    "https://github.com/Xharu/PaletteForge-Studio",
} as const;

export interface NavLinkItem {
  readonly label: string;
  readonly href: string;
  readonly external?: boolean;
}

export const NAV_LINKS: readonly NavLinkItem[] = [
  { label: "Colecciones", href: "#creative-collections" },
  { label: "Chromatic Lab", href: "#chromatic-lab" },
  { label: "Print", href: "#print-collection" },
  { label: "Reference Studio", href: "#reference-studio" },
  { label: "Tecnología", href: "#technology" },
  { label: "API Docs", href: EXTERNAL_URLS.swaggerDocs, external: true },
] as const;
