"use client"
import { useState, useEffect } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/input"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Play, Save, Plus, Trash2, Database, BarChart3 } from "lucide-react"

export default function AnalystPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [datasets, setDatasets] = useState<any[]>([])
  const [selected, setSelected] = useState("")
  const [cells, setCells] = useState<any[]>([
    { id:"1", sql:"SELECT * FROM orders_demo LIMIT 10", result: null, chart: null },
  ])
  const [saving, setSaving] = useState(false)

  useEffect(()=>{ if(orgId){ fetchDatasets() }},[orgId])
  async function fetchDatasets(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0]) setSelected(d[0].id) }
  }
  async function runCell(idx:number){
    const cell = cells[idx]
    const ds = datasets.find((d:any)=>d.id===selected)
    if(!ds) return alert("Select dataset")
    const r = await fetch(`${API_URL}/api/query`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ sql: cell.sql, dataset_id: selected, organization_id: orgId }) })
    const j = await r.json()
    if(r.ok){
      const updated = [...cells]
      updated[idx] = { ...cell, result: j, chart: j.row_count>0 ? { type: j.columns.length>=2?"Bar":"Table", data: j.rows.slice(0,10) } : null }
      setCells(updated)
    } else {
      alert(j.detail || "Query failed")
    }
  }
  function addCell(){
    setCells([...cells, { id: Date.now().toString(), sql:"SELECT region, SUM(amount) as revenue FROM orders_demo GROUP BY region", result: null }])
  }
  function updateCell(idx:number, sql:string){
    const updated = [...cells]
    updated[idx].sql = sql
    setCells(updated)
  }
  async function saveCell(idx:number){
    const cell = cells[idx]
    setSaving(true)
    await fetch(`${API_URL}/api/analyses`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ title: `Notebook Cell ${idx+1}`, question: cell.sql.slice(0,100), dataset_id: selected, organization_id: orgId, sql: cell.sql, chart_spec: cell.chart || {}, evidence: {}, result: cell.result || {} }) })
    setSaving(false)
    alert("Saved to Analyses")
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/analyst" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Analyst</Link><Link href="/chat" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Chat</Link><Link href="/catalog" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Catalog</Link></nav><div className="ml-auto flex items-center gap-2"><select value={selected} onChange={e=>setSelected(e.target.value)} className="rounded-xl border glass px-3 py-2 text-sm">{datasets.map((d:any)=><option key={d.id} value={d.id}>{d.name}</option>)}</select><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-7xl px-6 py-6 grid lg:grid-cols-12 gap-6">
        <Card className="lg:col-span-3 p-4 h-fit">
          <div className="font-semibold text-sm flex items-center gap-2"><Database className="h-4 w-4 text-primary" /> Data Catalog</div>
          <div className="mt-3 space-y-2">
            {datasets.map((d:any)=>(
              <div key={d.id} className={`rounded-xl border p-3 ${selected===d.id?"bg-primary text-white border-primary":"glass"}`}>
                <div className="font-medium text-sm">{d.name}</div><div className="text-xs opacity-70">{d.row_count} rows • Q{d.quality_score}</div>
              </div>
            ))}
          </div>
          <div className="mt-4 p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs">Role: analyst+ can run queries. Viewers blocked.</div>
        </Card>

        <div className="lg:col-span-9 space-y-4">
          <Card className="p-4 flex items-center justify-between">
            <div><div className="font-bold" style={{ fontFamily:"var(--font-heading)" }}>Notebook</div><div className="text-xs text-muted-foreground">Question → SQL → Result → Chart → Insight — chain analyses</div></div>
            <Button size="sm" onClick={addCell} className="shadow-glow"><Plus className="h-3 w-3 mr-1" /> Add Cell</Button>
          </Card>

          {cells.map((cell, idx)=>(
            <Card key={cell.id} className="overflow-hidden">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm">Cell {idx+1} • Notebook</CardTitle>
                  <div className="flex gap-1">
                    <Button size="sm" onClick={()=>runCell(idx)} className="h-7 text-xs"><Play className="h-3 w-3 mr-1" /> Run</Button>
                    <Button size="sm" variant="outline" onClick={()=>saveCell(idx)} className="h-7 text-xs"><Save className="h-3 w-3 mr-1" /> Save</Button>
                    <Button size="sm" variant="ghost" onClick={()=>setCells(cells.filter((_,i)=>i!==idx))} className="h-7 text-xs text-red-600"><Trash2 className="h-3 w-3" /></Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <Textarea value={cell.sql} onChange={e=>updateCell(idx, e.target.value)} className="font-mono text-xs min-h-[60px]" placeholder="SELECT ..." />
                {cell.result && (
                  <div className="rounded-xl border overflow-hidden">
                    <div className="px-3 py-2 bg-muted/20 text-xs font-bold flex items-center gap-2"><BarChart3 className="h-3 w-3" /> Result • {cell.result.row_count} rows • {cell.result.duration_ms}ms</div>
                    <div className="overflow-x-auto max-h-[200px]">
                      <table className="w-full text-xs">
                        <thead className="bg-muted/30"><tr>{cell.result.columns?.map((c:string)=><th key={c} className="px-3 py-2 text-left">{c}</th>)}</tr></thead>
                        <tbody>{cell.result.rows?.slice(0,5).map((r:any,i:number)=><tr key={i} className="border-t"><td colSpan={99} className="p-0"><div className="flex">{cell.result.columns.map((c:string)=><span key={c} className="px-3 py-1.5 flex-1 truncate font-mono text-[11px]">{String(r[c]??"")}</span>)}</div></td></tr>)}</tbody>
                      </table>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  )
}
