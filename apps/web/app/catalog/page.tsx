"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { Upload, Database, Shield, Eye, Trash2, Search, FileText, Sparkles, Layers, TrendingUp, Check, ArrowRight, Compass, Radio } from "lucide-react"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"

export default function CatalogPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [datasets,setDatasets]=useState<any[]>([])
  const [selected,setSelected]=useState<any>(null)
  const [schema,setSchema]=useState<any>(null)
  const [uploading,setUploading]=useState(false)
  const [dragOver,setDragOver]=useState(false)

  useEffect(()=>{ if(orgId) fetchList() },[orgId])
  async function fetchList(){
    const r = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok){ const d=await r.json(); setDatasets(d); if(d[0] && !selected) selectDataset(d[0]) }
  }
  async function selectDataset(ds:any){
    setSelected(ds)
    const r = await fetch(`${API_URL}/api/datasets/${ds.id}/schema`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setSchema(await r.json())
  }
  async function upload(file: File){
    if(!file || !orgId) return
    setUploading(true)
    const fd = new FormData()
    fd.append("file", file)
    fd.append("organization_id", orgId)
    fd.append("name", file.name.replace(/\.[^/.]+$/,""))
    const r = await fetch(`${API_URL}/api/datasets/upload`, { method:"POST", headers:{ Authorization:`Bearer ${token}` }, body: fd })
    setUploading(false)
    if(r.ok){ await fetchList() } else { alert((await r.json()).detail || "Upload failed") }
  }

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 text-center glass"><Link href="/login" className="text-primary font-medium hover:underline">Sign in required →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <div className="orb orb-indigo h-[500px] w-[500px] -top-40 right-0 opacity-10 animate-float pointer-events-none" />
      <div className="orb orb-cyan h-[400px] w-[400px] bottom-0 left-0 opacity-10 animate-float-slow pointer-events-none" />

      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20 backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/" className="flex items-center gap-2.5"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors">Ask AI</Link>
            <Link href="/catalog" className="px-3 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow font-medium">Data</Link>
            <Link href="/dashboard" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors">Dashboards</Link>
            <Link href="/alerts" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors">Alerts</Link>
            <Link href="/insights" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors hidden xl:inline-flex">Insights</Link>
            <Link href="/brief" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors hidden xl:inline-flex">Brief</Link>
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 text-xs glass px-3 py-1.5 rounded-full"><span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> {user?.email}</div>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <div className="relative mx-auto max-w-7xl px-6 py-8 grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-5">
          <Card className="overflow-hidden shadow-premium hover:shadow-premium-lg transition-shadow">
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center gap-2.5"><div className="h-8 w-8 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><Upload className="h-4 w-4" /></div> Upload dataset</CardTitle>
              <CardDescription>CSV, XLSX, JSON up to 50MB • PII auto-detected</CardDescription>
            </CardHeader>
            <CardContent>
              <div
                onDragOver={e=>{e.preventDefault(); setDragOver(true)}}
                onDragLeave={()=>setDragOver(false)}
                onDrop={e=>{e.preventDefault(); setDragOver(false); const f=e.dataTransfer.files[0]; if(f) upload(f)}}
                className={`rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-300 ${dragOver?"bg-primary/5 border-primary/30 shadow-glow scale-[1.02]":"glass hover:border-primary/20 hover:shadow-premium"}`}
              >
                <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-primary/10 to-violet/10 border border-primary/10 grid place-items-center mx-auto"><Database className="h-6 w-6 text-primary" /></div>
                <div className="text-sm font-semibold mt-3">Drop file here or</div>
                <label className="mt-3 inline-block"><input type="file" accept=".csv,.xlsx,.xls,.json" className="hidden" onChange={e=>{ const f=e.target.files?.[0]; if(f) upload(f)}} /><Button variant="outline" size="sm" disabled={uploading} className="rounded-xl">{uploading?"Uploading…":"Browse files"}</Button></label>
                <div className="text-[11px] text-muted-foreground mt-3 glass px-2 py-1 rounded-full inline-flex">Validated: encoding, delimiter, types, PII</div>
              </div>
              <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                {[
                  {k:"50MB", l:"Max size"},
                  {k:"PII", l:"Auto detect"},
                  {k:"96+", l:"Quality"},
                ].map(s=> <div key={s.k} className="rounded-xl glass p-2.5"><div className="font-bold text-sm">{s.k}</div><div className="text-[10px] text-muted-foreground uppercase tracking-widest">{s.l}</div></div>)}
              </div>
            </CardContent>
          </Card>

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-xs font-bold tracking-widest text-muted-foreground uppercase flex items-center gap-2"><Layers className="h-3.5 w-3.5" /> Datasets <span className="glass px-2 py-0.5 rounded-full text-[10px] font-mono">{datasets.length}</span></div>
              <Badge variant="glass" className="text-[10px]"><Radio className="h-3 w-3 text-emerald-500" /> Live • pgvector</Badge>
            </div>
            {datasets.map(ds=>(
              <button key={ds.id} onClick={()=>selectDataset(ds)} className={`w-full text-left rounded-2xl border p-4 transition-all duration-300 hover-lift ${selected?.id===ds.id?"glass-strong shadow-glow border-primary/20 ring-1 ring-primary/10":"glass hover:shadow-premium"}`}>
                <div className="flex items-start justify-between gap-2">
                  <div className="font-semibold text-sm flex items-center gap-2"><div className={`h-7 w-7 rounded-lg grid place-items-center text-white shadow-sm ${selected?.id===ds.id?"bg-gradient-to-br from-primary to-violet":"bg-muted text-muted-foreground"}`}><Database className="h-3.5 w-3.5" /></div> {ds.name}</div>
                  {ds.is_demo && <Badge variant="warning" className="text-[10px]">DEMO</Badge>}
                </div>
                <div className="text-xs text-muted-foreground mt-2 flex items-center gap-2">
                  <span className="glass px-2 py-1 rounded-full">{ds.row_count} rows</span>
                  <span className="glass px-2 py-1 rounded-full">{ds.column_count} cols</span>
                  <span className={`px-2 py-1 rounded-full font-bold text-[10px] ${ds.quality_score>85?"bg-emerald-500 text-white":"bg-amber-500 text-white"}`}>Q{ds.quality_score}</span>
                </div>
                <div className="text-xs text-muted-foreground truncate mt-1.5">{ds.description}</div>
              </button>
            ))}
            {!datasets.length && <Card className="p-8 text-center glass"><div className="h-10 w-10 rounded-xl bg-muted grid place-items-center mx-auto"><Database className="h-5 w-5 text-muted-foreground" /></div><div className="text-sm font-medium mt-3">No datasets yet</div><div className="text-xs text-muted-foreground">Upload a CSV to see live profile & schema.</div></Card>}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-5">
          {!selected ? (
            <Card className="p-12 text-center glass"><div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center mx-auto shadow-glow"><Compass className="h-6 w-6" /></div><div className="font-semibold mt-4">Select a dataset</div><div className="text-sm text-muted-foreground">Choose from left to inspect schema, profile, and sample rows.</div></Card>
          ) : (
            <>
              <Card className="overflow-hidden shadow-premium hover:shadow-premium-lg transition-shadow">
                <div className="h-1 bg-gradient-to-r from-primary via-violet to-cyan" />
                <CardHeader>
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <CardTitle className="flex items-center gap-2"><span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> {selected.name}</CardTitle>
                      <CardDescription className="mt-1.5 leading-relaxed">{selected.description}</CardDescription>
                    </div>
                    <Badge variant={selected.quality_score>80?"success":"warning"} className="shrink-0 shadow-sm">Quality {selected.quality_score}</Badge>
                  </div>
                </CardHeader>
                <CardContent className="grid grid-cols-3 gap-4 text-center">
                  <div className="rounded-2xl glass p-4 hover-lift"><div className="text-2xl font-bold tabular-nums">{selected.row_count.toLocaleString()}</div><div className="text-xs text-muted-foreground uppercase tracking-widest font-medium">Rows</div></div>
                  <div className="rounded-2xl glass p-4 hover-lift"><div className="text-2xl font-bold tabular-nums">{selected.column_count}</div><div className="text-xs text-muted-foreground uppercase tracking-widest font-medium">Columns</div></div>
                  <div className="rounded-2xl glass p-4 hover-lift bg-gradient-to-br from-primary/5 to-violet/5"><div className="text-2xl font-bold tabular-nums text-gradient-indigo">{selected.quality_score}</div><div className="text-xs text-muted-foreground uppercase tracking-widest font-medium">Quality</div></div>
                </CardContent>
              </Card>

              <Card className="shadow-premium">
                <CardHeader className="flex flex-row items-center justify-between gap-3">
                  <CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-muted grid place-items-center"><Search className="h-3.5 w-3.5" /></div> Schema</CardTitle>
                  <Badge variant="glass" className="font-mono text-xs">{schema?.columns?.length || 0} cols • pgvector</Badge>
                </CardHeader>
                <CardContent className="overflow-x-auto p-0">
                  <table className="w-full text-sm">
                    <thead><tr className="text-xs text-muted-foreground border-y border-border/40 bg-muted/20"><th className="text-left py-3 px-4 font-bold uppercase tracking-widest">Column</th><th className="text-left">Type</th><th className="text-left">PII</th><th className="text-left">Null %</th><th className="text-left">Sample</th></tr></thead>
                    <tbody>
                      {schema?.columns?.map((c:any)=>(
                        <tr key={c.name} className="border-b border-border/20 last:border-0 hover:bg-muted/20 transition-colors">
                          <td className="py-3 px-4 font-mono text-xs font-bold flex items-center gap-2"><span className="h-6 w-6 rounded-lg bg-muted grid place-items-center text-[10px]">{c.name[0].toUpperCase()}</span> {c.name}</td>
                          <td className="text-xs"><Badge variant="outline" className="font-mono text-[11px]">{c.type}</Badge></td>
                          <td>{c.stats?.is_pii ? <Badge variant="warning" className="text-[10px]">PII</Badge> : <span className="text-muted-foreground/40">—</span>}</td>
                          <td className="text-xs tabular-nums">{c.stats?.null_pct ?? 0}%</td>
                          <td className="text-xs text-muted-foreground truncate max-w-[180px]">{(c.stats?.sample_values || []).join(", ") || `${c.stats?.min ?? ""} → ${c.stats?.max ?? ""}`}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {schema?.sample_rows?.length>0 && (
                    <div className="p-4">
                      <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground mb-3 flex items-center gap-2"><Eye className="h-3.5 w-3.5" /> Sample rows • Read-only</div>
                      <div className="rounded-xl overflow-hidden border border-border/40 shadow-inner">
                        <table className="w-full text-xs">
                          <thead className="bg-muted/30 backdrop-blur"><tr>{Object.keys(schema.sample_rows[0]).map(k=><th key={k} className="px-3 py-2.5 text-left whitespace-nowrap font-bold border-b border-border/40">{k}</th>)}</tr></thead>
                          <tbody>{schema.sample_rows.map((r:any,i:number)=><tr key={i} className="border-t border-border/20 hover:bg-muted/10"><td colSpan={99} className="p-0"><div className="flex">{Object.values(r).map((v:any,j:number)=><span key={j} className="px-3 py-2 whitespace-nowrap flex-1 truncate font-mono text-[11px]">{String(v)}</span>)}</div></td></tr>)}</tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card className="shadow-premium hover:shadow-premium-lg transition-shadow">
                <CardHeader><CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center"><FileText className="h-3.5 w-3.5" /></div> Data profile • Deterministic</CardTitle><CardDescription>Computed, not hallucinated • Quality score, distributions, PII stats</CardDescription></CardHeader>
                <CardContent>
                  <pre className="bg-[#070B1F] text-emerald-300 rounded-2xl p-4 overflow-x-auto whitespace-pre-wrap text-xs leading-relaxed border border-white/5 shadow-inner max-h-[320px] overflow-y-auto">{JSON.stringify(selected.profile, null, 2).slice(0,4000)}</pre>
                  <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground"><Shield className="h-3 w-3 text-emerald-500" /> Profile is computed via pandas • no LLM guessing</div>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
