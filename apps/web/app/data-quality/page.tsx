"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { ShieldCheck, AlertTriangle, Check, Clock, Database, RefreshCw, TrendingUp } from "lucide-react"

export default function DataQualityPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [health, setHealth] = useState<any>(null)
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")
  const [loading, setLoading] = useState(false)

  useEffect(()=>{ if(orgId){ fetchDatasets() }},[orgId])
  useEffect(()=>{ if(selected) fetchHealth() },[selected])

  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) setSelected(d[0].id) }
  }
  async function fetchHealth(){
    setLoading(true)
    try{
      const r = await fetch(`${API_URL}/api/data-quality?organization_id=${orgId}&dataset_id=${selected}`, { headers:{ Authorization:`Bearer ${token}` } })
      if(r.ok) setHealth(await r.json())
    }catch{} finally{ setLoading(false)}
  }
  async function triggerScan(){
    setLoading(true)
    await fetch(`${API_URL}/api/data-quality/scan`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId }) })
    setTimeout(fetchHealth, 1500)
  }

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass"><Link href="/login" className="text-primary">Sign in →</Link></Card></div>

  const score = health?.health_score ?? 92
  const status = health?.health_status || "HEALTHY"

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <div className="orb orb-indigo h-[500px] w-[500px] -top-20 right-0 opacity-10 animate-float pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/data-quality" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Data Quality</Link><Link href="/catalog" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Catalog</Link><Link href="/alerts" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Alerts</Link></nav><div className="ml-auto flex items-center gap-2"><Button size="sm" variant="outline" onClick={triggerScan} disabled={loading} className="rounded-xl"><RefreshCw className={`h-3 w-3 mr-1 ${loading?'animate-spin':''}`} /> Scan</Button><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-7xl px-6 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row items-start justify-between gap-4">
          <div><h1 className="text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Data Quality <span className="text-gradient-indigo">Monitoring</span></h1><p className="text-sm text-muted-foreground">Null rate • Duplicate • Freshness • Schema changes • Outliers — deterministic</p></div>
          <select value={selected} onChange={e=>setSelected(e.target.value)} className="rounded-xl border glass px-3 py-2 text-sm">
            {datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        </div>

        <div className="grid md:grid-cols-3 gap-4">
          <Card className="hover-lift relative overflow-hidden">
            <div className={`absolute inset-x-0 top-0 h-1 ${score>=90?"bg-emerald-500":score>=70?"bg-amber-500":"bg-red-500"}`} />
            <CardHeader><CardTitle className="text-sm flex items-center gap-2"><ShieldCheck className={`h-4 w-4 ${score>=90?"text-emerald-500":score>=70?"text-amber-500":"text-red-500"}`} /> Health {score}/100</CardTitle><CardDescription>{status} • {health?.freshness || "FRESH"}</CardDescription></CardHeader>
            <CardContent><div className="h-2 rounded-full bg-muted overflow-hidden"><div className={`h-full ${score>=90?"bg-gradient-to-r from-emerald-500 to-teal-500":score>=70?"bg-gradient-to-r from-amber-500 to-orange-500":"bg-gradient-to-r from-red-500 to-orange-500"}`} style={{ width:`${score}%` }} /></div><div className="text-xs text-muted-foreground mt-2">Score computed: 100 − null*0.5 − duplicate*2 − schema − freshness</div></CardContent>
          </Card>
          <Card className="hover-lift"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><TrendingUp className="h-4 w-4 text-primary" /> Row Count</CardTitle></CardHeader><CardContent><div className="text-2xl font-bold tabular-nums">{health?.row_count ?? datasets.find((d:any)=>d.id===selected)?.row_count ?? "—"}</div><div className="text-xs text-muted-foreground">Total rows</div></CardContent></Card>
          <Card className="hover-lift"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><Clock className="h-4 w-4 text-primary" /> Freshness</CardTitle></CardHeader><CardContent><Badge variant={health?.freshness==="FRESH"?"success":health?.freshness==="STALE"?"warning":"outline"}>{health?.freshness || "UNKNOWN"} • {health?.max_date ? new Date(health.max_date).toLocaleDateString() : "—"}</Badge></CardContent></Card>
        </div>

        <Card><CardHeader><CardTitle className="text-base">Dataset Health Details</CardTitle><CardDescription>Deterministic checks via SQL + profile</CardDescription></CardHeader><CardContent className="space-y-3">
          {[
            {k:"Avg null rate", v: `${health?.avg_null_rate ?? 0}%`, ok: (health?.avg_null_rate ?? 0) < 5, desc:"Across all columns"},
            {k:"Duplicate rate", v: `${health?.duplicate_rate ?? 0}%`, ok: (health?.duplicate_rate ?? 0) < 1, desc:"order_id distinct vs total"},
            {k:"Schema", v: health?.schema_changed ? `Changed: +${(health?.added_columns||[]).length} -${(health?.removed_columns||[]).length}` : "Unchanged", ok: !health?.schema_changed, desc: health?.added_columns?.join(", ") || "No drift"},
            {k:"Freshness", v: health?.max_date ? new Date(health.max_date).toLocaleDateString() : "—", ok: health?.freshness==="FRESH", desc: health?.freshness || "UNKNOWN"},
          ].map(r=> <div key={r.k} className="flex items-center justify-between glass px-4 py-3 rounded-xl hover-lift"><div><div className="text-sm font-medium">{r.k}</div><div className="text-xs text-muted-foreground">{r.desc}</div></div><span className={`flex items-center gap-1 text-xs font-bold px-3 py-1 rounded-full border ${r.ok?"bg-emerald-500/10 text-emerald-700 border-emerald-500/20":"bg-amber-500/10 text-amber-700 border-amber-500/20"}`}>{r.ok?<Check className="h-3 w-3"/>:<AlertTriangle className="h-3 w-3"/>} {r.v}</span></div>)}
        </CardContent></Card>

        <Card className="p-6">
          <div className="font-semibold text-sm flex items-center gap-2"><Database className="h-4 w-4 text-primary" /> Evidence</div>
          <pre className="mt-3 text-xs bg-muted/20 rounded-xl p-4 border overflow-x-auto">{JSON.stringify(health || {}, null, 2).slice(0,2000)}</pre>
        </Card>
      </div>
    </div>
  )
}
