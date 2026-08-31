"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"
import { Bell, AlertTriangle, Activity, TrendingDown, Zap, Shield, Play, Pause, Trash2, Search, Plus, Eye, Check, Clock, BarChart3 } from "lucide-react"

export default function AlertsPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [alerts, setAlerts] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [events, setEvents] = useState<Record<string, any[]>>({})
  const [loading, setLoading] = useState(true)
  const [showNew, setShowNew] = useState(false)
  const [form, setForm] = useState({ name:"", dataset_id:"", condition_type:"threshold", severity:"WARNING", frequency:"daily", threshold:"", operator:"<", column:"amount" })
  const [investigating, setInvestigating] = useState<string|null>(null)
  const [investigation, setInvestigation] = useState<any>(null)

  useEffect(()=>{ if(orgId) load() }, [orgId])
  async function load(){
    setLoading(true)
    try{
      const [a, d] = await Promise.all([
        fetch(`${API_URL}/api/alerts?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } }).then(r=>r.json()).catch(()=>[]),
        fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } }).then(r=>r.json()).catch(()=>[]),
      ])
      setAlerts(Array.isArray(a)?a:[]); setDatasets(Array.isArray(d)?d:[])
      if(d.length && !form.dataset_id) setForm(f=>({...f, dataset_id: d[0].id}))
    }catch{} finally{ setLoading(false)}
  }

  async function createAlert(){
    if(!form.name || !form.dataset_id) return alert("Name and dataset required")
    const cfg: any = { column: form.column }
    if(form.condition_type==="threshold"){ cfg.operator=form.operator; cfg.threshold=parseFloat(form.threshold); cfg.column=form.column }
    if(form.condition_type==="percentage_change"){ cfg.threshold_percent=parseFloat(form.threshold); cfg.direction="down"; cfg.column=form.column }
    if(form.condition_type==="anomaly"){ cfg.threshold=parseFloat(form.threshold||"3"); cfg.column=form.column }
    const payload = { name: form.name, description: "", dataset_id: form.dataset_id, organization_id: orgId, condition_type: form.condition_type, condition_config: cfg, severity: form.severity, frequency: form.frequency, cooldown_minutes: 60 }
    const r = await fetch(`${API_URL}/api/alerts`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify(payload) })
    if(r.ok){ setShowNew(false); load() } else { alert((await r.json()).detail || "Failed") }
  }

  async function evaluate(id:string){
    const r = await fetch(`${API_URL}/api/alerts/${id}/evaluate`, { method:"POST", headers:{ Authorization:`Bearer ${token}` } })
    const j = await r.json()
    alert(j.triggered ? `Triggered! Metric ${j.metric_value}` : `Not triggered. ${j.error||""} Evidence: ${JSON.stringify(j.evidence||{}).slice(0,200)}`)
    load()
  }

  async function investigate(id:string){
    setInvestigating(id)
    setInvestigation(null)
    const r = await fetch(`${API_URL}/api/alerts/${id}/investigate`, { method:"POST", headers:{ Authorization:`Bearer ${token}` } })
    const j = await r.json()
    setInvestigation(j.investigation)
    setInvestigating(null)
  }

  async function togglePause(a:any){
    const newStatus = a.status==="ACTIVE" ? "PAUSED" : "ACTIVE"
    await fetch(`${API_URL}/api/alerts/${a.id}`, { method:"PATCH", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ status: newStatus }) })
    load()
  }

  async function remove(id:string){
    if(!confirm("Delete alert?")) return
    await fetch(`${API_URL}/api/alerts/${id}`, { method:"DELETE", headers:{ Authorization:`Bearer ${token}` } })
    load()
  }

  async function loadEvents(id:string){
    const r = await fetch(`${API_URL}/api/alerts/${id}/events`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const j=await r.json(); setEvents(e=>({...e, [id]: j})) }
  }

  const counts = { CRITICAL: alerts.filter(a=>a.severity==="CRITICAL").length, WARNING: alerts.filter(a=>a.severity==="WARNING").length, INFO: alerts.filter(a=>a.severity==="INFO").length }

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass"><Link href="/login" className="text-primary font-medium">Sign in required →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <div className="orb orb-indigo h-[500px] w-[500px] -top-40 right-0 opacity-10 animate-float pointer-events-none" />

      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20 backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Ask AI</Link>
            <Link href="/alerts" className="px-4 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow font-medium">Alerts</Link>
            <Link href="/catalog" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Data</Link>
            <Link href="/dashboard" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Dashboards</Link>
            <Link href="/brief" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Brief</Link>
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <Badge variant="glass" className="hidden sm:inline-flex"><Bell className="h-3 w-3" /> Alerts • {alerts.length}</Badge>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <div className="relative mx-auto max-w-7xl px-6 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row items-start justify-between gap-4">
          <div>
            <h1 className="text-[28px] font-bold tracking-tight flex items-center gap-3" style={{ fontFamily:"var(--font-heading)" }}><div className="h-9 w-9 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center shadow-glow"><Bell className="h-5 w-5" /></div> Alerts <Badge variant="glass" className="ml-2">{alerts.length}</Badge></h1>
            <p className="text-sm text-muted-foreground mt-1">Deterministic monitoring • threshold / % change / anomaly / trend / forecast • no LLM for decisions</p>
          </div>
          <Button onClick={()=>setShowNew(!showNew)} className="shadow-glow"><Plus className="h-4 w-4 mr-1" /> New Alert</Button>
        </div>

        <div className="grid grid-cols-3 gap-4">
          <Card className="hover-lift border-amber-500/20"><CardContent className="p-4 text-center"><div className="text-2xl font-bold text-amber-600">{counts.CRITICAL}</div><div className="text-xs uppercase tracking-widest font-bold text-muted-foreground">Critical</div></CardContent></Card>
          <Card className="hover-lift border-amber-500/20"><CardContent className="p-4 text-center"><div className="text-2xl font-bold text-amber-600">{counts.WARNING}</div><div className="text-xs uppercase tracking-widest font-bold text-muted-foreground">Warning</div></CardContent></Card>
          <Card className="hover-lift"><CardContent className="p-4 text-center"><div className="text-2xl font-bold">{counts.INFO}</div><div className="text-xs uppercase tracking-widest font-bold text-muted-foreground">Info</div></CardContent></Card>
        </div>

        {showNew && (
          <Card className="p-6 glass-strong shadow-premium-xl animate-scale-in">
            <CardTitle className="text-base">Create Alert</CardTitle>
            <div className="grid sm:grid-cols-2 gap-4 mt-4">
              <div><label className="text-xs font-medium">Name</label><Input value={form.name} onChange={e=>setForm({...form, name:e.target.value})} placeholder="Revenue Drop >10%" className="mt-1" /></div>
              <div><label className="text-xs font-medium">Dataset</label><select value={form.dataset_id} onChange={e=>setForm({...form, dataset_id:e.target.value})} className="mt-1 w-full rounded-xl border glass px-3 py-2.5 text-sm"><option value="">Select</option>{datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name} • {d.table_name}</option>)}</select></div>
              <div><label className="text-xs font-medium">Condition</label><select value={form.condition_type} onChange={e=>setForm({...form, condition_type:e.target.value})} className="mt-1 w-full rounded-xl border glass px-3 py-2.5 text-sm"><option value="threshold">Threshold (revenue &lt; X)</option><option value="percentage_change">% Change (↓ &gt;10%)</option><option value="anomaly">Anomaly (z-score &gt;3)</option><option value="trend">Trend (declining N periods)</option><option value="forecast_deviation">Forecast deviation</option></select></div>
              <div><label className="text-xs font-medium">Severity</label><select value={form.severity} onChange={e=>setForm({...form, severity:e.target.value})} className="mt-1 w-full rounded-xl border glass px-3 py-2.5 text-sm"><option>INFO</option><option>WARNING</option><option>CRITICAL</option></select></div>
              <div><label className="text-xs font-medium">Column</label><Input value={form.column} onChange={e=>setForm({...form, column:e.target.value})} placeholder="amount" className="mt-1" /></div>
              <div><label className="text-xs font-medium">Threshold / %</label><Input value={form.threshold} onChange={e=>setForm({...form, threshold:e.target.value})} placeholder="10" className="mt-1" /></div>
              {form.condition_type==="threshold" && <div><label className="text-xs font-medium">Operator</label><select value={form.operator} onChange={e=>setForm({...form, operator:e.target.value})} className="mt-1 w-full rounded-xl border glass px-3 py-2.5 text-sm"><option value="<">{"<"}</option><option value=">">{">"}</option><option value="<=">{"<="}</option><option value=">=">{">="}</option></select></div>}
              <div><label className="text-xs font-medium">Frequency</label><select value={form.frequency} onChange={e=>setForm({...form, frequency:e.target.value})} className="mt-1 w-full rounded-xl border glass px-3 py-2.5 text-sm"><option value="hourly">Hourly</option><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="manual">Manual</option></select></div>
            </div>
            <div className="mt-4 flex gap-2"><Button onClick={createAlert} className="shadow-glow">Create</Button><Button variant="outline" onClick={()=>setShowNew(false)}>Cancel</Button></div>
          </Card>
        )}

        <div className="grid gap-4">
          {alerts.map(a=>(
            <Card key={a.id} className="hover:shadow-premium-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-[15px] flex items-center gap-2"><span className={`h-2 w-2 rounded-full ${a.severity==="CRITICAL"?"bg-red-500":a.severity==="WARNING"?"bg-amber-500":"bg-blue-500"} animate-pulse`} /> {a.name} <Badge variant={a.severity==="CRITICAL"?"warning":a.severity==="WARNING"?"warning":"glass"} className="ml-2 text-[10px]">{a.severity}</Badge><Badge variant="outline" className="text-[10px]">{a.status}</Badge></CardTitle>
                    <CardDescription className="mt-1">{a.condition_type} • {JSON.stringify(a.condition_config)} • {a.frequency} • next {a.next_run_at ? new Date(a.next_run_at).toLocaleString() : "manual"} • triggers {a.trigger_count}</CardDescription>
                  </div>
                  <div className="flex gap-1.5">
                    <Button size="sm" variant="outline" onClick={()=>evaluate(a.id)} className="h-8"><Play className="h-3 w-3 mr-1" /> Evaluate</Button>
                    <Button size="sm" onClick={()=>investigate(a.id)} disabled={investigating===a.id} className="h-8 shadow-glow"><Search className="h-3 w-3 mr-1" /> Investigate</Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="outline" onClick={()=>togglePause(a)} className="h-7 text-xs"><Pause className="h-3 w-3 mr-1" /> {a.status==="ACTIVE"?"Pause":"Resume"}</Button>
                  <Button size="sm" variant="outline" onClick={()=>loadEvents(a.id)} className="h-7 text-xs"><Eye className="h-3 w-3 mr-1" /> Events</Button>
                  <Button size="sm" variant="ghost" onClick={()=>remove(a.id)} className="h-7 text-xs text-red-600"><Trash2 className="h-3 w-3 mr-1" /> Delete</Button>
                  <span className="ml-auto text-xs text-muted-foreground glass px-2 py-1 rounded-full">Dataset {a.dataset_id.slice(0,8)} • {new Date(a.created_at).toLocaleDateString()}</span>
                </div>
                {events[a.id] && (
                  <div className="rounded-xl border overflow-hidden">
                    <div className="px-3 py-2 bg-muted/20 text-xs font-bold flex items-center gap-2"><Clock className="h-3 w-3" /> Recent Events • {events[a.id].length}</div>
                    <div className="divide-y">
                      {events[a.id].slice(0,5).map((ev:any)=>(
                        <div key={ev.id} className="p-3 text-xs flex items-center justify-between">
                          <div><span className="font-mono font-bold">{new Date(ev.triggered_at).toLocaleString()}</span> • {ev.severity} • {ev.status} • value {ev.metric_value?.toFixed?.(0)} {ev.delta_percent ? `(${ev.delta_percent.toFixed(1)}%)` : ""}</div>
                          <Badge variant="outline" className="text-[10px]">{ev.evidence?.sql?.slice(0,30) || "no sql"}</Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {investigating===a.id && <div className="text-xs text-muted-foreground">Investigating…</div>}
                {investigation && <div className="rounded-xl glass p-4 text-sm prose prose-sm max-w-none" dangerouslySetInnerHTML={{ __html: investigation.content?.replace(/\n/g,"<br/>") || JSON.stringify(investigation).slice(0,500) }} />}
              </CardContent>
            </Card>
          ))}
          {!alerts.length && !loading && <Card className="p-12 text-center glass"><Bell className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-3">No alerts yet</div><div className="text-sm text-muted-foreground">Create one: “Alert me when revenue drops &gt;10%”</div></Card>}
        </div>
      </div>
    </div>
  )
}
