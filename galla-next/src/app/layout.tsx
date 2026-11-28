import type { Metadata, Viewport } from "next";
import { Instrument_Sans, Noto_Sans_Devanagari, Noto_Sans_Tamil } from "next/font/google";
import "./globals.css";
import "./galla.css";

const sans = Instrument_Sans({ variable: "--font-sans", subsets: ["latin"], weight: ["400", "500", "600"] });
const tamil = Noto_Sans_Tamil({ variable: "--font-ta", subsets: ["tamil"], weight: ["400", "500"] });
const deva = Noto_Sans_Devanagari({ variable: "--font-hi", subsets: ["devanagari"], weight: ["400", "500"] });

export const metadata: Metadata = {
  title: "Galla",
  description: "Voice billing that listens to the kirana counter",
  appleWebApp: { capable: true, title: "Galla", statusBarStyle: "default" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#f7f4ee",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${tamil.variable} ${deva.variable}`}>
      <body>{children}</body>
    </html>
  );
}
