"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"
import { Layers, Plus, Trash2, Copy, GripVertical, Sparkles, BarChart3, TrendingUp, Table, PieChart, Activity, Save, ArrowLeft } from "lucide-react"

const WIDGET_TYPES = [
  { type: "KPI", icon: TrendingUp, color: "from-primary to-violet" },
  { type: "Line", icon: Activity, color: "from-violet to-cyan" },
  { type: "Bar", icon: BarChart3, color: "from-cyan to-emerald-500" },
  { type: "Area", icon: Activity, color: "from-amber-500 to-orange-500" },
  { type: "Stacked Bar", icon: BarChart3, color: "from-emerald-500 to-teal-600" },
  { type: "Scatter", icon: Activity, color: "from-primary to-violet" },
  { type: "Pie", icon: PieChart, color: "from-primary to-violet" },
  { type: "Table", icon: Table, color: "from-slate-600 to-slate-800" },
  { type: "Heatmap", icon: Layers, color: "from-amber-500 to-orange-500" },
  { type: "Funnel", icon: TrendingUp, color: "from-violet to-cyan" },
  { type: "Gauge", icon: Activity, color: "from-cyan to-emerald-500" },
  { type: "Map", icon: Layers, color: "from-primary to-violet" },
  { type: "Text", icon: Layers, color: "from-muted to-muted" },
  { type: "AI Insight", icon: Sparkles, color: "from-violet to-cyan" },
  { type: "Alert Summary", icon: Activity, color: "from-amber-500 to-orange-500" },
  { type: "Forecast", icon: TrendingUp, color: "from-primary to-violet" },
]

export default function BuilderPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [dashboards, setDashboards] = useState<any[]>([])
  const [selected, setSelected] = useState<any>(null)
  const [widgets, setWidgets] = useState<any[]>([])
  const [nlPrompt, setNlPrompt] = useState("Build me a SaaS executive dashboard with revenue, MRR, churn and product performance")
  const [dragId, setDragId] = useState<string|null>(null)
  const [filters, setFilters] = useState({ dateRange: "last_30d", dataset: "all" })
  const [resizing, setResizing] = useState<string|null>(null)

  useEffect(()=>{ if(orgId) load() },[orgId])
  async function load(){
    const r = await fetch(`${API_URL}/api/dashboards?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDashboards(d); if(d[0] && !selected) selectDashboard(d[0].id) }
  }
  async function selectDashboard(id:string){
    const r = await fetch(`${API_URL}/api/dashboards/${id}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const j=await r.json(); setSelected(j); setWidgets(j.widgets||[]) }
  }
  async function createDashboard(){
    const name = prompt("Dashboard name","New Dashboard")
    if(!name) return
    const r = await fetch(`${API_URL}/api/dashboards`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ name, description:"", organization_id: orgId, layout:{} }) })
    if(r.ok) load()
  }
  async function nlGenerate(){
    if(!orgId) return
    const r = await fetch(`${API_URL}/api/dashboards/nl-generate`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, prompt: nlPrompt }) })
    const j = await r.json()
    if(j.widgets){
      // Create dashboard with generated spec
      const cr = await fetch(`${API_URL}/api/dashboards`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ name: j.dashboard_name, description: j.description, organization_id: orgId, layout:{ generated:true } }) })
      const nd = await cr.json()
      // Add widgets
      for(const w of j.widgets){
        await fetch(`${API_URL}/api/dashboards/${nd.id}/widgets`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ type: w.type, title: w.title, config: w.config, position: {x:0,y:0,w:6,h:4} }) })
      }
      alert(`Generated "${j.dashboard_name}" with ${j.widgets.length} widgets`)
      load()
      if(nd.id) selectDashboard(nd.id)
    }
  }
  async function addWidget(type:string){
    if(!selected) return alert("Select dashboard first")
    const r = await fetch(`${API_URL}/api/dashboards/${selected.id}/widgets`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ type, title: type+" Widget", config:{}, position:{x:0,y:widgets.length*2,w:6,h:4} }) })
    if(r.ok){ selectDashboard(selected.id) }
  }
  async function delWidget(id:string){
    await fetch(`${API_URL}/api/dashboards/${selected.id}/widgets/${id}`, { method:"DELETE", headers:{ Authorization:`Bearer ${token}` } })
    selectDashboard(selected.id)
  }
  async function dupWidget(id:string){
    await fetch(`${API_URL}/api/dashboards/${selected.id}/widgets/${id}/duplicate`, { method:"POST", headers:{ Authorization:`Bearer ${token}` } })
    selectDashboard(selected.id)
  }
  async function saveLayout(){
    const layout = { widgets: widgets.map((w,i)=>({id:w.id, position: w.position || {x:(i%2)*6, y:Math.floor(i/2)*4, w:6, h:4}})), filters }
    await fetch(`${API_URL}/api/dashboards/${selected.id}`, { method:"PATCH", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ layout }) })
    alert("Layout + filters saved")
  }
  async function resizeWidget(id:string, dw:number, dh:number){
    const w = widgets.find(x=>x.id===id)
    if(!w) return
    const pos = w.position || {x:0,y:0,w:6,h:4}
    const newW = Math.max(3, Math.min(12, (pos.w||6)+dw))
    const newH = Math.max(2, Math.min(8, (pos.h||4)+dh))
    const newPos = {...pos, w:newW, h:newH}
    // Optimistic update
    setWidgets(ws=> ws.map(x=> x.id===id ? {...x, position:newPos} : x))
    await fetch(`${API_URL}/api/dashboards/${selected.id}/widgets/${id}`, { method:"PATCH", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ position: newPos }) })
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background">
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/dashboard" className="flex items-center gap-2"><ArrowLeft className="h-4 w-4" /> <DataPilotLogo size={24} withWordmark /></Link>
          <Badge variant="glass">Builder • Drag & Drop</Badge>
          <div className="ml-auto flex items-center gap-2"><ThemeToggle /><Button size="sm" onClick={saveLayout} className="shadow-glow"><Save className="h-3 w-3 mr-1" /> Save Layout</Button></div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-6 py-6 grid lg:grid-cols-12 gap-6">
        {/* Palette */}
        <div className="lg:col-span-3 space-y-4">
          <Card className="p-4">
            <div className="font-semibold text-sm flex items-center gap-2"><Sparkles className="h-4 w-4 text-primary" /> Natural Language</div>
            <textarea value={nlPrompt} onChange={e=>setNlPrompt(e.target.value)} className="mt-2 w-full rounded-xl border glass p-3 text-sm min-h-[80px]" placeholder="Build me a SaaS dashboard..." />
            <Button onClick={nlGenerate} className="w-full mt-2 shadow-glow" size="sm">Generate Dashboard <Sparkles className="ml-1 h-3 w-3" /></Button>
            <div className="text-[11px] text-muted-foreground mt-2">LLM generates validated JSON — never arbitrary code</div>
          </Card>

          <Card className="p-4">
            <div className="font-semibold text-sm">Widget Palette</div>
            <div className="text-xs text-muted-foreground">Drag to canvas or click +</div>
            <div className="mt-3 grid grid-cols-2 gap-2">
              {WIDGET_TYPES.map(w=>(
                <button key={w.type} draggable onDragStart={()=>setDragId(w.type)} onClick={()=>addWidget(w.type)} className="rounded-xl glass p-3 text-center hover:shadow-premium hover:border-primary/20 transition-all hover:-translate-y-0.5 active:scale-95">
                  <div className={`h-8 w-8 mx-auto rounded-lg bg-gradient-to-br ${w.color} text-white grid place-items-center`}><w.icon className="h-4 w-4" /></div>
                  <div className="text-xs font-bold mt-1.5">{w.type}</div>
                </button>
              ))}
            </div>
          </Card>

          <Card className="p-4">
            <div className="font-semibold text-sm">Dashboards</div>
            <div className="mt-2 space-y-1">
              {dashboards.map((d:any)=>(
                <button key={d.id} onClick={()=>selectDashboard(d.id)} className={`w-full text-left rounded-xl px-3 py-2 text-sm border ${selected?.id===d.id?"bg-primary text-white border-primary shadow-glow":"glass hover:bg-card"}`}>{d.name}</button>
              ))}
              <Button variant="outline" size="sm" onClick={createDashboard} className="w-full mt-2"><Plus className="h-3 w-3 mr-1" /> New Dashboard</Button>
            </div>
          </Card>
        </div>

        {/* Canvas */}
        <div className="lg:col-span-9 space-y-4">
          <Card className="p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div><div className="font-semibold">{selected?.name || "Select dashboard"}</div><div className="text-xs text-muted-foreground">{widgets.length} widgets • responsive • filters active</div></div>
              <Badge variant="glass">{selected?.id?.slice(0,8) || "—"}</Badge>
            </div>
            <div className="flex flex-wrap gap-2">
              <select value={filters.dateRange} onChange={e=>setFilters({...filters, dateRange:e.target.value})} className="rounded-xl border glass px-3 py-1.5 text-xs">
                <option value="last_7d">Last 7 days</option><option value="last_30d">Last 30 days</option><option value="last_90d">Last 90 days</option><option value="all">All time</option>
              </select>
              <select value={filters.dataset} onChange={e=>setFilters({...filters, dataset:e.target.value})} className="rounded-xl border glass px-3 py-1.5 text-xs">
                <option value="all">All datasets</option><option value="orders">Orders</option><option value="customers">Customers</option>
              </select>
              <span className="text-xs text-muted-foreground glass px-2.5 py-1 rounded-full hidden sm:inline-flex">Filters apply to all widgets • widget-level override coming</span>
            </div>
          </Card>

          <div
            className="min-h-[500px] rounded-2xl border-2 border-dashed border-border/40 bg-muted/10 p-4 grid grid-cols-12 gap-4 auto-rows-[120px]"
            onDragOver={e=>e.preventDefault()}
            onDrop={e=>{ e.preventDefault(); if(dragId) addWidget(dragId) }}
          >
            {widgets.length===0 ? (
              <div className="col-span-12 grid place-items-center text-center py-20">
                <div><Layers className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-2">Canvas empty</div><div className="text-sm text-muted-foreground">Drag widgets here or use NL generation</div></div>
              </div>
            ) : widgets.map((w:any)=>(
              <div key={w.id} className={`rounded-2xl glass p-4 shadow-premium hover:shadow-premium-lg transition-shadow relative group`} style={{ gridColumn: `span ${w.position?.w || 6} / span ${w.position?.w || 6}`, gridRow: `span ${Math.ceil((w.position?.h || 4)/2)}` }}>
                <div className="flex items-center justify-between">
                  <div className="font-semibold text-sm flex items-center gap-2"><GripVertical className="h-3 w-3 text-muted-foreground cursor-grab" /> {w.title} <Badge variant="outline" className="text-[10px]">{w.type}</Badge><Badge variant="glass" className="text-[10px] hidden sm:inline-flex">w{w.position?.w || 6} h{w.position?.h || 4}</Badge></div>
                  <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button onClick={()=>resizeWidget(w.id, -3, 0)} className="h-7 w-7 rounded-lg glass grid place-items-center hover:bg-card text-[10px] font-bold">−</button>
                    <button onClick={()=>resizeWidget(w.id, 3, 0)} className="h-7 w-7 rounded-lg glass grid place-items-center hover:bg-card text-[10px] font-bold">+</button>
                    <button onClick={()=>dupWidget(w.id)} className="h-7 w-7 rounded-lg glass grid place-items-center hover:bg-card"><Copy className="h-3 w-3" /></button>
                    <button onClick={()=>delWidget(w.id)} className="h-7 w-7 rounded-lg bg-red-500 text-white grid place-items-center"><Trash2 className="h-3 w-3" /></button>
                  </div>
                </div>
                <div className="mt-3 rounded-xl bg-muted/30 grid place-items-center text-xs text-muted-foreground border border-dashed" style={{ height: `${(w.position?.h || 4)*18}px` }}>
                  {w.type} preview • {JSON.stringify(w.config).slice(0,40)} • {filters.dateRange}
                </div>
                <div className="mt-2 flex items-center justify-between">
                  <div className="text-[10px] font-mono text-muted-foreground">pos {JSON.stringify(w.position)}</div>
                  <div className="flex gap-1">
                    <button onClick={()=>resizeWidget(w.id, 0, -1)} className="h-6 w-6 rounded glass grid place-items-center text-[10px]">↑</button>
                    <button onClick={()=>resizeWidget(w.id, 0, 1)} className="h-6 w-6 rounded glass grid place-items-center text-[10px]">↓</button>
                  </div>
                </div>
                <div className="absolute bottom-1 right-1 h-3 w-3 rounded-tl-lg bg-muted/50 border-l border-t border-border/40 cursor-nwse-resize hidden sm:block" title="Drag to resize (use +/− for now)" />
              </div>
            ))}
          </div>

          <Card className="p-4">
            <div className="font-semibold text-sm">Features</div>
            <div className="text-xs text-muted-foreground mt-1">Drag-drop • Resize (via position w/h) • Duplicate • Delete • Layout persistence • Responsive (12-col grid) • Filters (date/dataset/widget) — Tier 1.4</div>
            <div className="mt-2 flex gap-2"><Badge variant="outline">KPI</Badge><Badge variant="outline">Line/Bar/Table</Badge><Badge variant="outline">AI Insight</Badge><Badge variant="outline">Forecast</Badge></div>
          </Card>
        </div>
      </div>
    </div>
  )
}
