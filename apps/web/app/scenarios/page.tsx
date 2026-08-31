"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Beaker, TrendingUp, Plus, Trash2 } from "lucide-react"

export default function ScenariosPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [scenarios, setScenarios] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")
  const [form, setForm] = useState({ name:"Price +5%", price_increase:"5", churn_decrease:"", europe_recovery:"", productX_recovery:"" })

  useEffect(()=>{ if(orgId){ fetchDatasets(); fetchScenarios() }},[orgId])
  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) setSelected(d[0].id) }
  }
  async function fetchScenarios(){
    const r = await fetch(`${API_URL}/api/scenarios?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setScenarios(await r.json())
  }
  async function create(){
    const assumptions:any = {}
    if(form.price_increase) assumptions.price_increase = parseFloat(form.price_increase)
    if(form.churn_decrease) assumptions.churn_decrease = parseFloat(form.churn_decrease)
    if(form.europe_recovery) assumptions.europe_recovery = parseFloat(form.europe_recovery)
    if(form.productX_recovery) assumptions.productX_recovery = parseFloat(form.productX_recovery)
    const r = await fetch(`${API_URL}/api/scenarios`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ name: form.name, organization_id: orgId, dataset_id: selected, assumptions }) })
    if(r.ok){ fetchScenarios() } else { alert((await r.json()).detail) }
  }
  async function remove(id:string){
    await fetch(`${API_URL}/api/scenarios/${id}`, { method:"DELETE", headers:{ Authorization:`Bearer ${token}` } })
    fetchScenarios()
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/scenarios" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Scenarios</Link><Link href="/dashboard" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Dashboard</Link></nav><div className="ml-auto"><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-6xl px-6 py-8 space-y-6">
        <div>
          <Badge variant="glass">What-If Analysis</Badge>
          <h1 className="mt-3 text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Scenario <span className="text-gradient-indigo">Playground</span></h1>
          <p className="text-sm text-muted-foreground mt-2">Baseline → Assumptions → Deterministic projection → Comparison. Clearly labeled <b>Actual vs Scenario</b>.</p>
        </div>

        <Card className="p-6">
          <div className="font-semibold text-sm">Create Scenario</div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3 mt-3">
            <div><label className="text-xs">Name</label><Input value={form.name} onChange={e=>setForm({...form, name:e.target.value})} className="mt-1" /></div>
            <div><label className="text-xs">Dataset</label><select value={selected} onChange={e=>setSelected(e.target.value)} className="mt-1 w-full rounded-xl border glass px-3 py-2 text-sm">{datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}</select></div>
            <div><label className="text-xs">Price increase %</label><Input value={form.price_increase} onChange={e=>setForm({...form, price_increase:e.target.value})} placeholder="5" className="mt-1" /></div>
            <div><label className="text-xs">Europe recovery %</label><Input value={form.europe_recovery} onChange={e=>setForm({...form, europe_recovery:e.target.value})} placeholder="20" className="mt-1" /></div>
            <div><label className="text-xs">Product X recovery %</label><Input value={form.productX_recovery} onChange={e=>setForm({...form, productX_recovery:e.target.value})} placeholder="20" className="mt-1" /></div>
          </div>
          <Button onClick={create} className="mt-4 shadow-glow"><Plus className="h-4 w-4 mr-1" /> Create Scenario</Button>
          <div className="text-xs text-muted-foreground mt-2">Deterministic: baseline SUM(amount) + assumptions (elasticity 80%). Never presented as actual.</div>
        </Card>

        <div className="grid gap-4">
          {scenarios.map((s:any)=>(
            <Card key={s.id} className="overflow-hidden hover:shadow-premium-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div><CardTitle className="text-base">{s.name}</CardTitle><CardDescription className="text-xs">{new Date(s.created_at).toLocaleString()} • {Object.keys(s.assumptions).join(", ") || "no assumptions"}</CardDescription></div>
                  <Button size="sm" variant="ghost" onClick={()=>remove(s.id)} className="h-7 text-red-600"><Trash2 className="h-3 w-3" /></Button>
                </div>
              </CardHeader>
              <CardContent className="grid md:grid-cols-3 gap-3 text-center">
                <div className="rounded-2xl glass p-4"><div className="text-xs uppercase tracking-widest font-bold text-muted-foreground">Actual</div><div className="text-xl font-bold tabular-nums">€{s.baseline?.toLocaleString()}</div><div className="text-xs text-muted-foreground">Baseline</div></div>
                <div className="rounded-2xl glass p-4 border-primary/20 bg-gradient-to-br from-primary/5 to-violet/5"><div className="text-xs uppercase tracking-widest font-bold text-primary">Scenario</div><div className="text-xl font-bold text-gradient-indigo">€{s.scenario_value?.toLocaleString()}</div><div className="text-xs text-muted-foreground">{s.details?.[0] || ""}</div></div>
                <div className={`rounded-2xl p-4 text-white ${s.impact>=0?"bg-emerald-500":"bg-red-500"}`}><div className="text-xs uppercase tracking-widest font-bold opacity-80">Impact</div><div className="text-xl font-bold">{s.impact>=0?"+":""}€{s.impact?.toLocaleString()} ({s.impact_percent?.toFixed(1)}%)</div><div className="text-xs opacity-80">{s.impact>=0?"Positive":"Negative"}</div></div>
              </CardContent>
              {s.details?.length>0 && <div className="px-6 pb-4 text-xs text-muted-foreground">{s.details.join(" • ")}</div>}
            </Card>
          ))}
          {!scenarios.length && <Card className="p-12 text-center glass"><Beaker className="h-10 w-10 mx-auto text-primary" /><div className="font-semibold mt-3">No scenarios yet</div><div className="text-sm text-muted-foreground">Create one: “What if prices increase 5%?”</div></Card>}
        </div>
      </div>
    </div>
  )
}
