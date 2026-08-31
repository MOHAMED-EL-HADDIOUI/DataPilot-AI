"use client"
import Link from "next/link"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
export default function SettingsPage(){
  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/settings" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Settings</Link><Link href="/dashboard" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Overview</Link></nav><div className="ml-auto"><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-4xl px-6 py-8 space-y-6">
        <h1 className="text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Settings</h1>
        <div className="grid md:grid-cols-2 gap-4">
          <Card><CardHeader><CardTitle className="text-sm">AI Model Control Center</CardTitle><CardDescription>/settings/ai — primary/fallback, embedding, temperature, timeout</CardDescription></CardHeader><CardContent><Badge variant="outline">Admin only</Badge></CardContent></Card>
          <Card><CardHeader><CardTitle className="text-sm">Personalization</CardTitle><CardDescription>Timezone, currency, date format, default dataset</CardDescription></CardHeader></Card>
          <Card><CardHeader><CardTitle className="text-sm">Notifications</CardTitle><CardDescription>In-app • Email • Webhook • Slack/Teams ready</CardDescription></CardHeader></Card>
          <Card><CardHeader><CardTitle className="text-sm">AI Usage</CardTitle><CardDescription>/usage — tokens, cost by model/user/org</CardDescription></CardHeader></Card>
        </div>
        <Card className="p-8 text-center glass"><div className="font-semibold">Premium Settings — Tier 2/3</div><div className="text-sm text-muted-foreground">RBAC enforced, secrets never exposed to normal users.</div></Card>
      </div>
    </div>
  )
}
