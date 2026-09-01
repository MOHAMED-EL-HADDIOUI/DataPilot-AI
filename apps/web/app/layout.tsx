import type { Metadata } from "next"
import { Fira_Sans, Fira_Code, Instrument_Sans } from "next/font/google"
import "./globals.css"
import { ThemeProvider } from "@/components/theme-provider"
import { CommandPalette } from "@/components/command-palette"
import { CopilotProvider } from "@/components/copilot-provider"

const firaSans = Fira_Sans({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  variable: "--font-body",
  display: "swap",
})
const firaCode = Fira_Code({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-heading",
  display: "swap",
})
const instrument = Instrument_Sans({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-display",
  display: "swap",
})

export const metadata: Metadata = {
  title: "DataPilot AI — Ask your data. Understand your business.",
  description: "Secure AI Business Intelligence Agent. Natural language analytics with evidence-backed SQL, charts, and insights. Evidence-backed, no hallucinations.",
  icons: { icon: "/icon.svg" },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={`${firaSans.variable} ${firaCode.variable} ${instrument.variable}`}>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                const t = localStorage.getItem('datapilot-theme');
                const m = window.matchMedia('(prefers-color-scheme: dark)').matches;
                const isDark = t ? (t === 'dark' ? true : t === 'light' ? false : m) : m;
                document.documentElement.classList.add(isDark ? 'dark' : 'light');
                document.documentElement.style.colorScheme = isDark ? 'dark' : 'light';
              } catch {}
            `,
          }}
        />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased selection:bg-amber-500/20 selection:text-amber-900 dark:selection:bg-amber-400/20" style={{ fontFamily: "var(--font-body), system-ui, sans-serif" }}>
        <ThemeProvider><CopilotProvider><CommandPalette />{children}</CopilotProvider></ThemeProvider>
      </body>
    </html>
  )
}
