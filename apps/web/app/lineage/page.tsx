"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { GitBranch, Database, BarChart3, FileText, Layers, Sparkles } from "lucide-react"

export default function LineagePage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")
  const [lineage, setLineage] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  useEffect(()=>{ if(orgId){ fetchDatasets() }},[orgId])
  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) { setSelected(d[0].id); fetchLineage(d[0].id) } }
  }
  async function fetchLineage(id:string){
    setLoading(true)
    try{
      const r = await fetch(`${API_URL}/api/lineage/${id}`, { headers:{ Authorization:`Bearer ${token}` } })
      if(r.ok) setLineage(await r.json())
    }catch{} finally{ setLoading(false)}
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/lineage" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Lineage</Link><Link href="/catalog" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Catalog</Link><Link href="/metrics" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Metrics</Link></nav><div className="ml-auto flex items-center gap-2"><select value={selected} onChange={e=>{ setSelected(e.target.value); fetchLineage(e.target.value)}} className="rounded-xl border glass px-3 py-2 text-sm">{datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}</select><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-5xl px-6 py-8">
        <Badge variant="glass">Data Lineage • Real Dependencies</Badge>
        <h1 className="mt-3 text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Data → Metric → Dashboard → Insight</h1>
        <p className="text-sm text-muted-foreground mt-2">Generated from real dependencies — {lineage?.counts ? `${lineage.counts.columns} cols, ${lineage.counts.metrics} metrics, ${lineage.counts.dashboards} dashboards` : "loading..."}</p>

        {loading ? <div className="mt-8 text-center text-sm text-muted-foreground">Loading lineage…</div> : lineage ? (
          <div className="mt-8 space-y-3">
            <Card className="p-4 glass">
              <div className="font-semibold text-sm flex items-center gap-2"><Database className="h-4 w-4 text-primary" /> {lineage.dataset.name} <Badge variant="outline" className="ml-auto font-mono text-xs">{lineage.dataset.table}</Badge></div>
              <div className="text-xs text-muted-foreground mt-1">Root dataset • {lineage.nodes.length} nodes • {lineage.edges.length} edges</div>
            </Card>
            <div className="grid gap-2">
              {lineage.nodes.slice(1).map((n:any)=>(
                <Card key={n.id} className="p-3 flex items-center gap-3 hover-lift">
                  <div className={`h-8 w-8 rounded-lg grid place-items-center text-white ${n.type==="column"?"bg-slate-600":n.type==="metric"?"bg-violet-600":n.type==="dashboard"?"bg-primary":n.type==="insight"?"bg-amber-500":"bg-emerald-500"}`}>
                    {n.type==="column" ? <Layers className="h-4 w-4" /> : n.type==="metric" ? <GitBranch className="h-4 w-4" /> : n.type==="dashboard" ? <BarChart3 className="h-4 w-4" /> : <FileText className="h-4 w-4" />}
                  </div>
                  <div><div className="font-medium text-sm">{n.label}</div><div className="text-xs text-muted-foreground capitalize">{n.type}</div></div>
                  <Badge variant="outline" className="ml-auto text-[10px]">{n.type}</Badge>
                </Card>
              ))}
            </div>
            <Card className="p-4">
              <div className="font-semibold text-sm">Edges (real)</div>
              <div className="text-xs font-mono bg-muted/20 rounded-xl p-3 mt-2 overflow-x-auto border">{lineage.edges.map((e:any)=> `${e.from.slice(0,8)} → ${e.to.slice(0,8)}`).join(" • ")}</div>
            </Card>
          </div>
        ) : (
          <Card className="mt-8 p-12 text-center glass"><Sparkles className="h-10 w-10 mx-auto text-primary" /><div className="font-semibold mt-3">Select dataset to see lineage</div></Card>
        )}
      </div>
    </div>
  )
}
