import { Be_Vietnam_Pro, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Be_Vietnam_Pro({
  variable: "--font-inter",
  weight: ["300", "400", "500", "600", "700"],
  subsets: ["latin", "vietnamese"],
});

const firaCode = JetBrains_Mono({
  variable: "--font-fira-code",
  subsets: ["latin", "vietnamese"],
});

export const metadata = {
  title: "Car Agent Console",
  description: "Next-gen interface for the Car Agent AI",
};

export default function RootLayout({ children }) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${firaCode.variable}`}
      suppressHydrationWarning
    >
      <body>{children}</body>
    </html>
  );
}
