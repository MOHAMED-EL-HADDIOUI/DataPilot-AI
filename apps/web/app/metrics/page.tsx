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
import { Calculator, Layers, Sparkles, Plus, History } from "lucide-react"

export default function MetricsPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [metrics, setMetrics] = useState<any[]>([])
  const [form, setForm] = useState({ name:"", expression:"", description:"" })
  const [showForm, setShowForm] = useState(false)

  useEffect(()=>{ if(orgId) load() },[orgId])
  async function load(){
    const r = await fetch(`${API_URL}/api/metrics?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setMetrics(await r.json())
  }
  async function create(){
    if(!form.name || !form.expression) return alert("Name and expression required")
    const r = await fetch(`${API_URL}/api/metrics`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ name: form.name, expression: form.expression, description: form.description, organization_id: orgId }) })
    if(r.ok){ setShowForm(false); setForm({ name:"", expression:"", description:""}); load() } else { alert((await r.json()).detail) }
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/metrics" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Metrics</Link><Link href="/chat" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Ask AI</Link><Link href="/lineage" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Lineage</Link></nav><div className="ml-auto flex items-center gap-2"><Button size="sm" onClick={()=>setShowForm(!showForm)} className="shadow-glow"><Plus className="h-4 w-4 mr-1" /> New Metric</Button><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-7xl px-6 py-8">
        <div className="flex items-center justify-between">
          <div><Badge variant="glass" className="gap-1"><Calculator className="h-3 w-3" /> Semantic Layer</Badge><h1 className="mt-3 text-[28px] font-bold tracking-tight" style={{ fontFamily:"var(--font-heading)" }}>Metrics <span className="text-gradient-indigo">Semantic Layer</span></h1><p className="text-sm text-muted-foreground mt-2">Define once, use everywhere — revenue, churn, MRR with versioning and lineage.</p></div>
          <Badge variant="outline" className="hidden sm:inline-flex">{metrics.length} metrics</Badge>
        </div>

        {showForm && (
          <Card className="mt-6 p-6 glass-strong">
            <div className="font-semibold text-sm">Create Metric</div>
            <div className="grid sm:grid-cols-3 gap-3 mt-3">
              <div><label className="text-xs">Name</label><Input value={form.name} onChange={e=>setForm({...form, name:e.target.value})} placeholder="Revenue" className="mt-1" /></div>
              <div className="sm:col-span-2"><label className="text-xs">SQL Expression</label><Input value={form.expression} onChange={e=>setForm({...form, expression:e.target.value})} placeholder="SUM(orders.amount)" className="mt-1 font-mono" /></div>
              <div className="sm:col-span-3"><label className="text-xs">Description</label><Input value={form.description} onChange={e=>setForm({...form, description:e.target.value})} placeholder="Net revenue excluding tax and refunds" className="mt-1" /></div>
            </div>
            <div className="mt-3 flex gap-2"><Button onClick={create} size="sm">Create</Button><Button variant="outline" size="sm" onClick={()=>setShowForm(false)}>Cancel</Button></div>
            <div className="text-xs text-muted-foreground mt-2">Versioning: each edit creates new version (history in audit logs). Test via <code className="bg-muted px-1 rounded">POST /api/metrics</code></div>
          </Card>
        )}

        <div className="mt-8 grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {metrics.map((m:any)=> <Card key={m.id} className="hover-lift group"><CardHeader><CardTitle className="text-sm flex items-center gap-2"><Layers className="h-4 w-4 text-primary" /> {m.name} <Badge variant="glass" className="ml-auto text-[10px]">v1</Badge></CardTitle><CardDescription className="font-mono text-xs bg-muted/30 rounded-lg p-2 border">{m.expression}</CardDescription></CardHeader><CardContent><div className="text-xs text-muted-foreground">{m.description || "No description"}</div><div className="mt-2 flex gap-1"><Badge variant="outline" className="text-[10px]">Currency</Badge><span className="text-[10px] text-muted-foreground ml-auto flex items-center gap-1"><History className="h-3 w-3" /> Versioned</span></div></CardContent></Card>)}
        </div>
        {!metrics.length && <Card className="mt-6 p-12 text-center glass"><Sparkles className="h-10 w-10 mx-auto text-primary" /><div className="font-semibold mt-3">No metrics yet</div><div className="text-sm text-muted-foreground">Create one: Revenue → SUM(orders.amount)</div></Card>}
      </div>
    </div>
  )
}
