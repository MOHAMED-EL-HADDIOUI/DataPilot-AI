"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"
import { Lightbulb, Search, Zap, Eye, Check, Clock, TrendingDown, AlertTriangle } from "lucide-react"

export default function InsightsPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [insights, setInsights] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")
  const [loading, setLoading] = useState(false)

  useEffect(()=>{ if(orgId){ fetchInsights(); fetchDatasets() }},[orgId])
  async function fetchInsights(){
    const r = await fetch(`${API_URL}/api/insights?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setInsights(await r.json())
  }
  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) setSelected(d[0].id) }
  }
  async function runDetective(){
    setLoading(true)
    try{
      const r = await fetch(`${API_URL}/api/insights/detective/run`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, dataset_id: selected }) })
      const j = await r.json()
      alert(`Detective found ${j.count} insights`)
      fetchInsights()
    }catch{} finally{ setLoading(false)}
  }
  async function updateStatus(id:string, status:string){
    await fetch(`${API_URL}/api/insights/${id}/status`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ status }) })
    fetchInsights()
  }

  const severityColor: any = { CRITICAL:"bg-red-500", HIGH:"bg-orange-500", MEDIUM:"bg-amber-500", LOW:"bg-blue-500", INFO:"bg-slate-500" }

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass"><Link href="/login" className="text-primary">Sign in →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Ask AI</Link>
            <Link href="/insights" className="px-4 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow">Insights</Link>
            <Link href="/alerts" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Alerts</Link>
            <Link href="/brief" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Brief</Link>
          </nav>
          <div className="ml-auto flex items-center gap-2"><ThemeToggle /><Badge variant="glass">{insights.length} insights</Badge></div>
        </div>
      </header>

      <div className="relative mx-auto max-w-7xl px-6 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row items-start justify-between gap-4">
          <div>
            <h1 className="text-[28px] font-bold tracking-tight flex items-center gap-3" style={{ fontFamily:"var(--font-heading)" }}><div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet to-cyan text-white grid place-items-center shadow-glow"><Lightbulb className="h-5 w-5" /></div> Insight Center</h1>
            <p className="text-sm text-muted-foreground mt-1">Centralized AI findings — ranked, evidence-backed, actionable</p>
          </div>
          <div className="flex items-center gap-2">
            <select value={selected} onChange={e=>setSelected(e.target.value)} className="rounded-xl border glass px-3 py-2 text-sm">
              {datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
            <Button onClick={runDetective} disabled={loading} className="shadow-glow"><Search className="h-4 w-4 mr-1" /> {loading?"Running…":"Run Detective"}</Button>
          </div>
        </div>

        <div className="grid gap-4">
          {insights.map(ins=>(
            <Card key={ins.id} className="hover:shadow-premium-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-[15px] flex items-center gap-2"><span className={`h-2 w-2 rounded-full ${severityColor[ins.severity]||"bg-slate-500"}`} /> {ins.title} <Badge variant="outline" className="text-[10px]">{ins.severity}</Badge><Badge variant="glass" className="text-[10px]">{ins.status}</Badge></CardTitle>
                    <CardDescription className="mt-1">{ins.metric} • {new Date(ins.created_at).toLocaleString()}</CardDescription>
                  </div>
                  <div className="flex gap-1">
                    <Button size="sm" variant="outline" onClick={()=>updateStatus(ins.id, "ACKNOWLEDGED")} className="h-7 text-xs"><Check className="h-3 w-3 mr-1" /> Ack</Button>
                    <Button size="sm" variant="outline" onClick={()=>updateStatus(ins.id, "RESOLVED")} className="h-7 text-xs">Resolve</Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="text-sm leading-relaxed">{ins.explanation}</div>
                {ins.evidence && <pre className="text-xs bg-muted/30 rounded-xl p-3 overflow-x-auto border">{JSON.stringify(ins.evidence, null, 2).slice(0,800)}</pre>}
                <div className="flex gap-2">
                  <Link href="/chat"><Button size="sm" variant="outline" className="h-7 text-xs"><Eye className="h-3 w-3 mr-1" /> Investigate</Button></Link>
                  <Badge variant="glass" className="text-xs">{ins.dataset_id?.slice(0,8) || "no dataset"}</Badge>
                </div>
              </CardContent>
            </Card>
          ))}
          {!insights.length && <Card className="p-12 text-center glass"><Zap className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-3">No insights yet</div><div className="text-sm text-muted-foreground">Run Data Detective on a dataset to discover ranked findings.</div></Card>}
        </div>
      </div>
    </div>
  )
}
