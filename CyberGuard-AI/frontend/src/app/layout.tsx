import type { Metadata } from "next";
import type { ReactNode } from "react";
import Providers from "@/components/Providers";
import { Inter, JetBrains_Mono } from "next/font/google";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const jetbrainsMono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });
import "@/styles/globals.css";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://cyberguard-ai-platform.loca.lt";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "CyberGuard AI — Intelligent Cybersecurity Threat Detection and Network Intelligence Platform",
    template: "%s | CyberGuard AI",
  },
  description:
    "CyberGuard AI is an intelligent cybersecurity threat detection and network intelligence platform. It analyses network traffic with Random Forest classification, Isolation Forest anomaly detection, a transparent rule engine and explainable risk scoring, then turns findings into investigations and reports.",
  keywords: [
    "CyberGuard AI", "cybersecurity", "threat detection", "network intelligence",
    "network traffic analysis", "anomaly detection", "Random Forest", "Isolation Forest",
    "CIC-IDS2017", "security operations centre", "SOC platform", "botnet detection",
  ],
  authors: [{ name: "Ayush Kumar" }],
  creator: "Ayush Kumar",
  alternates: { canonical: "/" },
  robots: { index: true, follow: true },
  verification: { google: "ohQpNHB5eQTzv7OJzTsoELx1o8TAjcmidq8HFo2s5C8" },
  openGraph: {
    type: "website",
    siteName: "CyberGuard AI",
    title: "CyberGuard AI — Intelligent Cybersecurity Threat Detection",
    description:
      "Multi-engine network threat detection: machine-learning classification, anomaly detection, rule engine and explainable risk scoring.",
    url: SITE_URL,
  },
  twitter: {
    card: "summary",
    title: "CyberGuard AI — Intelligent Cybersecurity Threat Detection",
    description:
      "Multi-engine network threat detection with explainable, auditable verdicts on every flow record.",
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="dark" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: "try{var t=localStorage.getItem('cyberguard-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}" }} /></head>
      <body className={`${inter.variable} ${jetbrainsMono.variable}`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
