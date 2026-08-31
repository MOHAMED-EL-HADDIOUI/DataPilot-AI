"use client"
import Link from "next/link"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
export default function HistoryPage(){
  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/analyses" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Analyses</Link><Link href="/history" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">History</Link></nav><div className="ml-auto"><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-7xl px-6 py-12">
        <h1 className="text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Analysis History</h1>
        <p className="text-sm text-muted-foreground">Today • 7d • 30d • 90d • My analyses • Organization</p>
        <Card className="mt-8 p-12 text-center glass"><div className="font-semibold">History is Saved Analyses</div><div className="text-sm text-muted-foreground">See <Link href="/analyses" className="text-primary underline">/analyses</Link> — filter by date, author, status. Coming: global search.</div></Card>
      </div>
    </div>
  )
}
