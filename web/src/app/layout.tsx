import type { Metadata } from "next";
import localFont from "next/font/local";
import { Footer } from "@/components/layout/Footer";
import { Header } from "@/components/layout/Header";
import { siteUrl } from "@/lib/site-url";
import "./globals.css";

const cormorant = localFont({
  src: "../../public/fonts/cormorantgaramond/CormorantGaramond-Variable.woff2",
  variable: "--font-cormorant",
  display: "swap",
  weight: "300 700",
});

const spaceGrotesk = localFont({
  src: "../../public/fonts/spacegrotesk/SpaceGrotesk-Variable.woff2",
  variable: "--font-space-grotesk",
  display: "swap",
  weight: "300 700",
});

const inter = localFont({
  src: "../../public/fonts/inter/Inter-Variable.woff2",
  variable: "--font-inter",
  display: "swap",
  preload: false,
  weight: "100 900",
});

const ibmPlexMono = localFont({
  src: [
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-Regular.woff2",
      weight: "400",
      style: "normal",
    },
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-Medium.woff2",
      weight: "500",
      style: "normal",
    },
    {
      path: "../../public/fonts/ibmplexmono/IBMPlexMono-SemiBold.woff2",
      weight: "600",
      style: "normal",
    },
  ],
  variable: "--font-ibm-plex-mono",
  display: "swap",
  preload: false,
});

const brand = "Palette Forge Studio";
const title = `${brand} — Paletas de museo para videojuegos`;
const description = "Explora cinco direcciones artísticas inspiradas en pinturas CC0, descarga recursos originales y compara cómo Reference Studio adapta color y composición.";
const socialImage = siteUrl ? {
  url: new URL("/palette-forge-social.jpg", siteUrl),
  width: 1200,
  height: 630,
  alt: "Palette Forge Studio con The Supper at Emmaus de Piazzetta y los cinco colores de la colección NOCTURNE.",
} : undefined;

export const metadata: Metadata = {
  metadataBase: siteUrl,
  applicationName: brand,
  title: {
    default: title,
    template: `%s | ${brand}`,
  },
  description,
  alternates: siteUrl ? { canonical: siteUrl } : undefined,
  robots: { index: Boolean(siteUrl), follow: true },
  openGraph: {
    title,
    description,
    siteName: brand,
    url: siteUrl,
    type: "website",
    locale: "es_ES",
    images: socialImage ? [socialImage] : undefined,
  },
  twitter: {
    card: "summary_large_image",
    title,
    description,
    images: socialImage ? [socialImage] : undefined,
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
        <a href="#contenido" className="skip-link">Saltar al contenido principal</a>
        <Header />
        {children}
        <Footer />
      </body>
    </html>
  );
}
