import type { Metadata } from "next";
import localFont from "next/font/local";
import { Footer } from "@/components/layout/Footer";
import { Header } from "@/components/layout/Header";
import "./globals.css";

const cormorant = localFont({
  src: "../../public/fonts/cormorantgaramond/CormorantGaramond-Variable.ttf",
  variable: "--font-cormorant",
  display: "swap",
  weight: "300 700",
});

const spaceGrotesk = localFont({
  src: "../../public/fonts/spacegrotesk/SpaceGrotesk-Variable.ttf",
  variable: "--font-space-grotesk",
  display: "swap",
  weight: "300 700",
});

const inter = localFont({
  src: "../../public/fonts/inter/Inter-Variable.ttf",
  variable: "--font-inter",
  display: "swap",
  weight: "100 900",
});

const ibmPlexMono = localFont({
  src: [
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-Regular.ttf",
      weight: "400",
      style: "normal",
    },
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-Medium.ttf",
      weight: "500",
      style: "normal",
    },
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-SemiBold.ttf",
      weight: "600",
      style: "normal",
    },
  ],
  variable: "--font-ibm-plex-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "Palette Forge Studio — From museum to game-ready color",
    template: "%s | Palette Forge Studio",
  },
  description:
    "Herramienta creativa que transforma paletas cromáticas de pinturas CC0 del Cleveland Museum of Art en pantallas temáticas, kits de assets y posters editoriales.",
  openGraph: {
    title: "Palette Forge Studio",
    description:
      "From museum to game-ready color. Paletas CC0, auditoría WCAG 2.1 y generación determinista de assets para videojuegos.",
    type: "website",
    locale: "es_ES",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="es"
      className={`${cormorant.variable} ${spaceGrotesk.variable} ${inter.variable} ${ibmPlexMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col bg-[#101214] font-sans text-[#F1EEE8] selection:bg-[#E5B77C] selection:text-[#101214]">
        <Header />
        {children}
        <Footer />
      </body>
    </html>
  );
}
