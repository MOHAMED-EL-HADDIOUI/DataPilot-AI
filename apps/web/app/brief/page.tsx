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
import { FileText, Sparkles, Calendar, Clock, RefreshCw, Check, ArrowRight, TrendingUp } from "lucide-react"

export default function BriefPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [brief, setBrief] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")

  useEffect(()=>{ if(orgId){ fetchDatasets() }},[orgId])
  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) setSelected(d[0].id) }
  }
  async function generate(){
    setLoading(true)
    try{
      const r = await fetch(`${API_URL}/api/brief/generate`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, dataset_id: selected }) })
      const j = await r.json()
      setBrief(j)
    }catch{} finally{ setLoading(false)}
  }
  useEffect(()=>{ if(selected) generate() },[selected])

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass"><Link href="/login" className="text-primary">Sign in →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Ask AI</Link>
            <Link href="/brief" className="px-4 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow">Brief</Link>
            <Link href="/alerts" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Alerts</Link>
            <Link href="/insights" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Insights</Link>
          </nav>
          <div className="ml-auto flex items-center gap-2"><ThemeToggle /><Badge variant="glass" className="hidden sm:inline-flex">Daily • Autonomous</Badge></div>
        </div>
      </header>

      <div className="relative mx-auto max-w-4xl px-6 py-8 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-[28px] font-bold tracking-tight flex items-center gap-3" style={{ fontFamily:"var(--font-heading)" }}><div className="h-9 w-9 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><FileText className="h-5 w-5" /></div> Executive Brief</h1>
            <p className="text-sm text-muted-foreground mt-1">Autonomous daily/weekly business brief — deterministic KPIs, anomalies, drivers, actions</p>
          </div>
          <Button onClick={generate} disabled={loading} className="shadow-glow"><RefreshCw className={`h-4 w-4 mr-1 ${loading?'animate-spin':''}`} /> {loading?"Generating…":"Refresh"}</Button>
        </div>

        <Card className="p-4 flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 text-xs"><Calendar className="h-3.5 w-3.5" /> Dataset</div>
          <select value={selected} onChange={e=>setSelected(e.target.value)} className="rounded-xl border glass px-3 py-2 text-sm">
            {datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <Badge variant="outline" className="ml-auto">Evidence-backed • No hallucinations</Badge>
        </Card>

        {!brief ? (
          <Card className="p-12 text-center glass"><Sparkles className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-3">No brief yet</div><div className="text-sm text-muted-foreground">Generate to see executive summary, wins, problems, forecast.</div></Card>
        ) : (
          <Card className="shadow-premium-xl overflow-hidden">
            <div className="h-1 bg-gradient-to-r from-primary via-violet to-cyan" />
            <CardHeader>
              <CardTitle className="text-xl flex items-center gap-2"><TrendingUp className="h-5 w-5 text-primary" /> {new Date().toLocaleDateString()} Brief — {datasets.find((d:any)=>d.id===selected)?.name}</CardTitle>
              <CardDescription>Generated {brief.generated_at ? new Date(brief.generated_at).toLocaleString() : "now"} • {brief.sections?.length} sections • Deterministic</CardDescription>
            </CardHeader>
            <CardContent className="prose prose-sm max-w-none prose-slate dark:prose-invert">
              <div dangerouslySetInnerHTML={{ __html: brief.brief?.replace(/\n/g,"<br/>").replace(/## (.*)/g,"<h3 class='font-bold mt-4'>$1</h3>") || "No content" }} />
              <div className="mt-6 grid gap-3">
                {brief.sections?.map((s:any,i:number)=>(
                  <div key={i} className="rounded-xl glass p-4 hover-lift">
                    <div className="font-semibold text-sm flex items-center gap-2"><Check className="h-4 w-4 text-emerald-500" /> {s.title}</div>
                    <div className="text-sm text-muted-foreground mt-1 leading-relaxed">{s.content}</div>
                  </div>
                ))}
              </div>
              <div className="mt-6 flex gap-2">
                <Link href="/chat"><Button size="sm">Investigate in Chat <ArrowRight className="ml-1 h-3 w-3" /></Button></Link>
                <Button size="sm" variant="outline" onClick={()=>navigator.clipboard.writeText(brief.brief)}>Copy Brief</Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
