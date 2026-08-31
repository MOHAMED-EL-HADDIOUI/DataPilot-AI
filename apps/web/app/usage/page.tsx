"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Cpu, DollarSign, Clock, TrendingUp } from "lucide-react"

export default function UsagePage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [usage, setUsage] = useState<any>(null)

  useEffect(()=>{ if(orgId) fetchUsage() },[orgId])
  async function fetchUsage(){
    const r = await fetch(`${API_URL}/api/usage?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setUsage(await r.json())
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/usage" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Usage</Link><Link href="/settings" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Settings</Link></nav><div className="ml-auto"><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-5xl px-6 py-8 space-y-6">
        <div><h1 className="text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>AI Usage <span className="text-gradient-indigo">Tracking</span></h1><p className="text-sm text-muted-foreground">Tokens, cost, latency by model — tenant-isolated, no secrets exposed</p></div>
        <div className="grid md:grid-cols-3 gap-4">
          <Card className="hover-lift"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><Cpu className="h-4 w-4 text-primary" /> Total Tokens</CardTitle></CardHeader><CardContent><div className="text-2xl font-bold tabular-nums">{usage?.total_tokens ?? 0}</div><div className="text-xs text-muted-foreground">{usage?.count ?? 0} requests</div></CardContent></Card>
          <Card className="hover-lift"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><DollarSign className="h-4 w-4 text-emerald-500" /> Total Cost</CardTitle></CardHeader><CardContent><div className="text-2xl font-bold tabular-nums">${usage?.total_cost ?? 0}</div><div className="text-xs text-muted-foreground">Estimated</div></CardContent></Card>
          <Card className="hover-lift"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><Clock className="h-4 w-4 text-violet-500" /> By Model</CardTitle></CardHeader><CardContent><div className="text-xs font-mono bg-muted/20 rounded-xl p-3 border">{usage?.by_model ? JSON.stringify(usage.by_model, null, 2) : "No usage yet — MockProvider free"}</div></CardContent></Card>
        </div>
        <Card className="p-8 text-center glass"><TrendingUp className="h-10 w-10 mx-auto text-primary" /><div className="font-semibold mt-3">Daily AI Usage Charts — Tier 3</div><div className="text-sm text-muted-foreground">Cost by model/user/org over time. Coming soon with Recharts.</div></Card>
      </div>
    </div>
  )
}
