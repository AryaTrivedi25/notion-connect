import type { Metadata } from "next";
import { ConnectionProvider } from "@/context/ConnectionContext";
import "./globals.css";

export const metadata: Metadata = {
  title: "Notion Integration",
  description: "Connect your Notion workspace.",
  icons: { icon: "data:," },   // no favicon
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ConnectionProvider>{children}</ConnectionProvider>
      </body>
    </html>
  );
}
