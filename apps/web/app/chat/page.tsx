"use client"
import { useState, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/input"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { Send, Database, BarChart3, Shield, Sparkles, Copy, Check, Loader2, Table as TableIcon, Compass, Search, Command, CornerDownLeft, ArrowRight, Eye, Zap, Layers, Sparkle, Bookmark, Bell, FileText, Lightbulb, History } from "lucide-react"
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid } from "recharts"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"

export default function ChatPage() {
  const { token, user, organizationId } = useAuthStore()
  const router = useRouter()
  const [message, setMessage] = useState("")
  const [loading, setLoading] = useState(false)
  const [messages, setMessages] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [selectedDataset, setSelectedDataset] = useState<string>("")
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [copied, setCopied] = useState<string | null>(null)
  const endRef = useRef<HTMLDivElement>(null)
  const [orgId, setOrgId] = useState<string | null>(organizationId)
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(()=>{ if(!token) router.push("/login") }, [token])
  useEffect(()=>{ if(user && !orgId) setOrgId(user.organizations?.[0]?.id || null) }, [user])
  useEffect(()=>{ if(orgId && token) fetchDatasets() }, [orgId, token])
  useEffect(()=>{ endRef.current?.scrollIntoView({ behavior:"smooth" }) }, [messages])

  async function fetchDatasets(){
    try{
      const res = await fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
      if(res.ok){ const data = await res.json(); setDatasets(data); if(data.length && !selectedDataset) {
        const preferred = data.find((d:any) => d.name?.toLowerCase().includes("orders")) || data.find((d:any) => d.table_name?.includes("orders")) || data[0]
        setSelectedDataset(preferred.id)
      } }
    }catch{}
  }

  const demoQuestions = [
    "Why did revenue drop in July?",
    "Which customers generated the most revenue?",
    "Compare revenue between France and Morocco",
    "Show monthly revenue for last 12 months",
    "Find unusual transactions",
    "Forecast revenue for next 3 months",
  ]

  async function send(msg?: string){
    const text = msg || message
    if(!text.trim() || !orgId) return
    const userMsg = { role:"user", content:text }
    setMessages(m=>[...m, userMsg])
    setMessage(""); setLoading(true)
    try{
      const res = await fetch(`${API_URL}/api/chat`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ message:text, organization_id:orgId, dataset_id:selectedDataset || undefined, conversation_id: conversationId }) })
      const data = await res.json()
      if(!res.ok) throw new Error(data.detail || "Chat failed")
      if(!conversationId) setConversationId(data.conversation_id)
      setMessages(m=>[...m, { role:"assistant", content:data.content, chart:data.chart, sql:data.sql, evidence:data.evidence, trace:data.trace, rows:data.rows, columns:data.columns }])
    }catch(e:any){
      setMessages(m=>[...m, { role:"assistant", content:`**Error:** ${e.message}` }])
    }finally{ setLoading(false) }
  }

  function copyText(t:string, id:string){ navigator.clipboard.writeText(t); setCopied(id); setTimeout(()=>setCopied(null),1500) }
  async function saveAnalysis(m:any, idx:number){
    try{
      const res = await fetch(`${API_URL}/api/analyses`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ title: m.chart?.title || `Analysis ${idx+1}`, question: messages[idx-1]?.content || m.content.slice(0,100), dataset_id: selectedDataset, organization_id: orgId, sql: m.sql || "", chart_spec: m.chart || {}, evidence: m.evidence || {}, result: { rows: m.rows || [], columns: m.columns || [] } }) })
      if(res.ok){ setCopied(`saved-${idx}`); setTimeout(()=>setCopied(null),1500) } else { alert("Save failed") }
    }catch{ alert("Save failed") }
  }

  if(!token) return null

  return (
    <div className="flex h-screen bg-background overflow-hidden relative">
      {/* Background mesh */}
      <div className="absolute inset-0 bg-gradient-to-b from-background via-background to-muted/10 pointer-events-none" />
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <div className="orb orb-indigo h-[600px] w-[600px] -top-40 -right-40 opacity-20 animate-float pointer-events-none" />
      <div className="orb orb-violet h-[400px] w-[400px] bottom-0 left-[320px] opacity-10 animate-float-slow pointer-events-none hidden lg:block" />

      {/* Sidebar — premium glass */}
      <aside className={`${mobileOpen ? "flex" : "hidden"} lg:flex w-[324px] glass-strong border-r border-border/40 flex-col shrink-0 relative z-20 backdrop-blur-xl`}>
        <div className="h-[64px] px-4 border-b border-border/40 flex items-center justify-between gap-2 bg-card/30">
          <DataPilotLogo size={28} withWordmark />
          <ThemeToggle />
        </div>
        <div className="p-4 space-y-4 flex-1 overflow-y-auto">
          <div className="rounded-2xl glass p-4 shadow-premium">
            <div className="flex items-center justify-between">
              <div className="text-[11px] font-bold tracking-widest text-muted-foreground uppercase flex items-center gap-1.5"><Database className="h-3 w-3" /> Dataset</div>
              <span className="font-mono text-[10px] glass px-2 py-1 rounded-full font-bold">{datasets.length}</span>
            </div>
            <div className="relative mt-3">
              <select value={selectedDataset} onChange={e=>setSelectedDataset(e.target.value)} className="w-full rounded-xl border border-border glass px-3 py-2.5 text-sm font-medium focus:border-primary/30 focus:shadow-glow transition-all">
                {datasets.map(d=><option key={d.id} value={d.id}>{d.name} • {d.row_count} rows • Q{d.quality_score}</option>)}
                {!datasets.length && <option>No datasets — upload in Catalog</option>}
              </select>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2">
              <a href="/catalog" className="flex items-center justify-center gap-1 text-xs font-medium rounded-xl glass py-2 hover:bg-card transition-colors"><Layers className="h-3 w-3" /> Catalog →</a>
              <a href="/dashboard" className="flex items-center justify-center gap-1 text-xs font-medium rounded-xl bg-gradient-to-br from-primary to-violet text-white py-2 shadow-glow hover:shadow-premium transition-all"><BarChart3 className="h-3 w-3" /> Dashboard →</a>
            </div>
            {datasets.find(d=>d.id===selectedDataset) && (
              <div className="mt-3 flex items-center gap-2 text-xs">
                <span className="inline-flex items-center gap-1.5 glass px-2.5 py-1 rounded-full"><Database className="h-3 w-3 text-primary" /> {datasets.find(d=>d.id===selectedDataset)?.column_count} cols</span>
                <span className="inline-flex items-center gap-1.5 glass px-2.5 py-1 rounded-full"><Shield className="h-3 w-3 text-emerald-500" /> pgvector</span>
              </div>
            )}
          </div>

          <div className="rounded-2xl glass p-3">
            <div className="text-[11px] font-bold tracking-widest text-muted-foreground uppercase flex items-center gap-1.5"><Compass className="h-3 w-3" /> OS • Proactive</div>
            <div className="mt-2 grid grid-cols-2 gap-1.5">
              <Link href="/alerts" className="flex items-center gap-1.5 rounded-xl glass px-2.5 py-2 text-xs font-medium hover:bg-card hover:border-primary/20 transition-colors"><Bell className="h-3 w-3 text-amber-500" /> Alerts</Link>
              <Link href="/brief" className="flex items-center gap-1.5 rounded-xl glass px-2.5 py-2 text-xs font-medium hover:bg-card transition-colors"><FileText className="h-3 w-3 text-primary" /> Brief</Link>
              <Link href="/insights" className="flex items-center gap-1.5 rounded-xl glass px-2.5 py-2 text-xs font-medium hover:bg-card transition-colors"><Lightbulb className="h-3 w-3 text-violet-500" /> Insights</Link>
              <Link href="/analyses" className="flex items-center gap-1.5 rounded-xl glass px-2.5 py-2 text-xs font-medium hover:bg-card transition-colors"><History className="h-3 w-3 text-cyan-500" /> Analyses</Link>
            </div>
          </div>

          <div className="space-y-3">
            <div className="text-[11px] font-bold tracking-widest text-muted-foreground uppercase flex items-center gap-1.5"><Command className="h-3 w-3" /> Try — command palette <kbd className="ml-auto hidden sm:inline-flex items-center gap-1 glass px-1.5 py-0.5 rounded text-[10px] font-mono">↵</kbd></div>
            <div className="relative group">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground group-focus-within:text-primary transition-colors" />
              <input placeholder="Search prompts… try 'July decline'" className="w-full rounded-xl border border-border glass pl-9 pr-3 py-2.5 text-xs focus:border-primary/30 focus:shadow-glow transition-all placeholder:text-muted-foreground/60" onKeyDown={e=>{
                if(e.key==='Enter'){
                  const v = (e.target as HTMLInputElement).value
                  if(v) send(v)
                }
              }} />
            </div>
            <div className="space-y-1.5">
              {demoQuestions.map((q,i)=>(
                <button key={q} onClick={()=>send(q)} className="w-full text-left text-xs rounded-xl glass p-3 hover:shadow-premium hover:border-primary/20 hover:translate-y-[-1px] active:translate-y-[0px] active:scale-[0.98] transition-all duration-200 flex items-center justify-between gap-3 group" style={{ animationDelay: `${i*40}ms` }}>
                  <span className="leading-relaxed font-medium group-hover:text-primary transition-colors">{q}</span><CornerDownLeft className="h-3.5 w-3.5 text-muted-foreground/50 group-hover:text-primary group-hover:translate-x-0.5 transition-all shrink-0" />
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-2xl bg-gradient-to-br from-[#070B1F] via-[#131A3A] to-[#1E1B4B] text-white p-4 relative overflow-hidden shadow-premium">
            <div className="absolute inset-0 bg-grid-premium opacity-10" />
            <div className="orb orb-indigo h-32 w-32 -top-10 -right-10 opacity-30" />
            <div className="relative">
              <div className="flex items-center gap-2 text-xs font-bold tracking-widest uppercase"><Shield className="h-3.5 w-3.5 text-amber-300" /> Security</div>
              <div className="mt-2 text-xs leading-relaxed text-white/70">AST → allowlist → LIMIT/timeout → read-only tx. Prompt injection treated as data.</div>
              <div className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-white/10 backdrop-blur border border-white/10 px-2.5 py-1 text-[11px] font-medium"><span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" /> Tenant-isolated • Audit logs</div>
            </div>
          </div>
        </div>
        <div className="p-4 border-t border-border/40 bg-card/20 backdrop-blur">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center text-xs font-bold shadow-glow shrink-0">{user?.email?.[0]?.toUpperCase()}</div>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold truncate">{user?.email}</div>
              <div className="text-[11px] text-muted-foreground truncate flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> {user?.organizations?.[0]?.name} • {user?.organizations?.[0]?.role}</div>
            </div>
          </div>
          <button onClick={()=>{ useAuthStore.getState().logout(); router.push("/login") }} className="mt-3 w-full text-xs font-medium rounded-xl glass py-2 hover:bg-card transition-colors">Sign out</button>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0 relative">
        <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-10 flex items-center px-4 gap-3">
          <button onClick={()=>setMobileOpen(!mobileOpen)} className="lg:hidden h-9 w-9 rounded-xl glass grid place-items-center">
            <Layers className="h-4 w-4" />
          </button>
          <div className="lg:hidden flex items-center gap-2"><DataPilotLogo size={24} /></div>
          <div className="hidden lg:flex items-center gap-2 text-sm font-medium">
            <Link href="/chat" className="px-3 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white text-xs font-bold shadow-glow">Ask AI</Link>
            <Link href="/alerts" className="px-3 py-1.5 rounded-full hover:bg-muted text-xs">Alerts</Link>
            <Link href="/brief" className="px-3 py-1.5 rounded-full hover:bg-muted text-xs hidden xl:inline-flex">Brief</Link>
            <Link href="/insights" className="px-3 py-1.5 rounded-full hover:bg-muted text-xs hidden xl:inline-flex">Insights</Link>
            <span className="text-muted-foreground/30 hidden lg:inline">/</span>
            <span className="hidden lg:flex items-center gap-2 glass px-3 py-1.5 rounded-full text-xs"><Database className="h-3.5 w-3.5 text-primary" /> {datasets.find(d=>d.id===selectedDataset)?.name || "Select dataset"}</span>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Badge variant="success" className="hidden sm:inline-flex gap-1.5 text-xs shadow-sm"><Sparkles className="h-3 w-3" /> Evidence-backed • pgvector</Badge>
            <div className="lg:hidden"><ThemeToggle /></div>
            <select value={selectedDataset} onChange={e=>setSelectedDataset(e.target.value)} className="lg:hidden rounded-xl glass px-2 py-2 text-xs max-w-[140px]">
              {datasets.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 scroll-smooth">
          {messages.length===0 && (
            <div className="max-w-3xl mx-auto pt-8 sm:pt-12">
              <div className="text-center">
                <div className="mx-auto h-14 w-14 rounded-2xl bg-gradient-to-br from-primary via-violet to-cyan flex items-center justify-center text-white shadow-glow animate-float"><Compass className="h-7 w-7" /></div>
                <h1 className="mt-5 text-[28px] font-bold tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>Ask your data</h1>
                <p className="mt-3 text-sm text-muted-foreground max-w-xl mx-auto leading-relaxed">Ask in natural language. The pilot inspects schema, generates secure SQL, runs deterministic analysis, and returns charts with evidence. <span className="font-medium text-foreground">Every number computed.</span></p>
                <div className="mt-3 inline-flex items-center gap-2 rounded-full glass px-3 py-1.5 text-xs font-medium shadow-premium"><span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> Live demo • 2,000 rows • Why? investigation</div>
              </div>
              <div className="mt-8 grid sm:grid-cols-2 gap-3 max-w-2xl mx-auto text-left">
                {demoQuestions.slice(0,4).map(q=>(
                  <button key={q} onClick={()=>send(q)} className="group rounded-2xl glass p-4 text-left hover:shadow-premium-lg hover:border-primary/20 hover:translate-y-[-2px] active:translate-y-[0px] active:scale-[0.98] transition-all duration-300">
                    <div className="flex items-start justify-between gap-3"><div className="font-medium text-sm leading-tight group-hover:text-primary transition-colors">{q}</div><div className="h-7 w-7 rounded-lg bg-muted group-hover:bg-primary group-hover:text-white grid place-items-center shrink-0 transition-colors"><ArrowRight className="h-3.5 w-3.5" /></div></div>
                    <div className="text-xs text-muted-foreground mt-2 flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> evidence + chart + SQL • ~30ms <Sparkle className="h-3 w-3 ml-auto opacity-0 group-hover:opacity-100 transition-opacity" /></div>
                  </button>
                ))}
              </div>
              <div className="mt-6 max-w-2xl mx-auto rounded-2xl glass p-4 flex items-start gap-3 text-xs text-muted-foreground">
                <div className="h-8 w-8 rounded-xl bg-emerald-500/10 border border-emerald-500/20 grid place-items-center shrink-0"><Shield className="h-4 w-4 text-emerald-600" /></div>
                <div><span className="font-semibold text-foreground">Viewers cannot run arbitrary SQL.</span> Try typing <span className="font-mono bg-muted px-1.5 py-0.5 rounded border text-xs">DROP TABLE</span> — it will be flagged as injection and treated as data.</div>
              </div>
            </div>
          )}
          {messages.map((m, idx)=>(
            <div key={idx} className={`max-w-4xl mx-auto w-full ${m.role==="user" ? "flex justify-end" : ""}`}>
              {m.role==="user" ? (
                <div className="rounded-2xl bg-gradient-to-br from-primary to-violet text-white px-5 py-3 text-sm max-w-[80%] shadow-glow animate-scale-in">{m.content}</div>
              ) : (
                <Card className="overflow-hidden shadow-premium hover:shadow-premium-lg transition-shadow duration-300 animate-slide-in">
                  <div className="p-5 sm:p-6 space-y-5">
                    {m.trace && m.trace.length>0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {m.trace.map((t:any,i:number)=>(
                          <span key={i} className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 text-[11px] font-medium text-emerald-700 dark:text-emerald-300 backdrop-blur" style={{ animationDelay: `${i*50}ms` }}>
                            <Check className="h-3 w-3" /> {t.step}
                          </span>
                        ))}
                      </div>
                    )}
                    <div className="prose prose-sm max-w-none prose-slate dark:prose-invert leading-relaxed" dangerouslySetInnerHTML={{ __html: renderMarkdown(m.content) }} />
                    {m.chart && m.chart.data && m.chart.data.length>0 && (
                      <div className="rounded-2xl glass p-5 shadow-premium">
                        <div className="flex items-center justify-between mb-3"><div className="text-sm font-bold flex items-center gap-2"><div className="h-6 w-6 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center"><BarChart3 className="h-3.5 w-3.5" /></div> {m.chart.title}</div><Badge variant="glass" className="font-mono text-[11px]">{m.chart.type} • {m.chart.data.length} pts</Badge></div>
                        <div className="h-[260px]">
                          <ResponsiveContainer width="100%" height="100%">
                            {m.chart.type==="line" ? (
                              <LineChart data={m.chart.data}>
                                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" opacity={0.5} />
                                <XAxis dataKey={m.chart.x} tick={{fontSize:11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} />
                                <YAxis tick={{fontSize:11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} />
                                <Tooltip contentStyle={{ borderRadius: 16, border: "1px solid hsl(var(--border))", background: "hsl(var(--card))", boxShadow: "var(--shadow-lg)" }} />
                                <Line type="monotone" dataKey={m.chart.y} stroke="hsl(var(--primary))" strokeWidth={2.5} dot={false} activeDot={{ r: 4, fill: "hsl(var(--primary))" }} />
                              </LineChart>
                            ) : (
                              <BarChart data={m.chart.data.slice(0,20)}>
                                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" opacity={0.5} />
                                <XAxis dataKey={m.chart.x} tick={{fontSize:11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} interval={0} angle={-12} textAnchor="end" height={50} />
                                <YAxis tick={{fontSize:11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} />
                                <Tooltip contentStyle={{ borderRadius: 16, border: "1px solid hsl(var(--border))", background: "hsl(var(--card))" }} />
                                <Bar dataKey={m.chart.y} fill="hsl(var(--primary))" radius={[8,8,0,0]} />
                              </BarChart>
                            )}
                          </ResponsiveContainer>
                        </div>
                      </div>
                    )}
                    {m.rows && m.rows.length>0 && (
                      <div className="rounded-2xl overflow-hidden border border-border/60 shadow-premium">
                        <div className="px-4 py-3 glass border-b flex items-center gap-2.5 text-xs font-semibold"><TableIcon className="h-4 w-4 text-primary" /> Results • {m.rows.length} rows • <span className="font-mono text-[11px] glass px-2 py-0.5 rounded-full">{m.columns.length} cols</span><Badge variant="success" className="ml-auto text-[10px]">Read-only</Badge></div>
                        <div className="overflow-x-auto max-h-[340px] bg-card">
                          <table className="w-full text-xs">
                            <thead className="bg-muted/30 sticky top-0 backdrop-blur"><tr>{m.columns.map((c:string)=><th key={c} className="px-4 py-2.5 text-left font-bold whitespace-nowrap border-b border-border/40">{c}</th>)}</tr></thead>
                            <tbody>{m.rows.slice(0,20).map((r:any,i:number)=><tr key={i} className="border-t border-border/30 hover:bg-muted/20 transition-colors"><td colSpan={m.columns.length} className="p-0"><div className="flex">{m.columns.map((c:string)=><span key={c} className="px-4 py-2.5 whitespace-nowrap flex-1 truncate font-mono text-[11px]">{String(r[c] ?? "")}</span>)}</div></td></tr>)}</tbody>
                          </table>
                        </div>
                      </div>
                    )}
                    {(m.sql || m.evidence) && (
                      <div className="grid gap-4">
                        {m.sql && (
                          <div className="rounded-2xl bg-[#070B1F] text-white p-4 overflow-hidden border border-white/5 shadow-premium">
                            <div className="flex items-center justify-between mb-3"><span className="text-[11px] tracking-widest uppercase text-white/50 font-mono flex items-center gap-2"><Zap className="h-3 w-3 text-amber-400" /> SQL • Read-only • Validated • LIMIT 1000</span><div className="flex gap-1.5"><button onClick={()=>{ fetch(`${API_URL}/api/feedback`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, target_type:"analysis", target_id: m.sql.slice(0,20), rating:"correct", reason:"", comment:"" }) }).then(()=>{ setCopied(`fb-good-${idx}`); setTimeout(()=>setCopied(null),1500) })}} className="text-xs flex items-center gap-1 hover:text-white bg-white/10 hover:bg-white/15 rounded-full px-2.5 py-1.5 transition-colors">👍</button><button onClick={()=>{ fetch(`${API_URL}/api/feedback`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, target_type:"analysis", target_id: m.sql.slice(0,20), rating:"incorrect", reason:"SQL incorrect", comment:"" }) }).then(()=>{ setCopied(`fb-bad-${idx}`); setTimeout(()=>setCopied(null),1500) })}} className="text-xs flex items-center gap-1 hover:text-white bg-white/10 hover:bg-white/15 rounded-full px-2.5 py-1.5 transition-colors">👎</button><button onClick={()=>saveAnalysis(m, idx)} className="text-xs flex items-center gap-1.5 hover:text-white bg-white/10 hover:bg-white/15 rounded-full px-3 py-1.5 transition-colors">{copied===`saved-${idx}` ? <Check className="h-3 w-3 text-emerald-400" /> : <Bookmark className="h-3 w-3" />} {copied===`saved-${idx}`?"Saved":"Save"}</button><button onClick={()=>copyText(m.sql, `sql-${idx}`)} className="text-xs flex items-center gap-1.5 hover:text-white bg-white/10 hover:bg-white/15 rounded-full px-3 py-1.5 transition-colors">{copied===`sql-${idx}` ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />} {copied===`sql-${idx}`?"Copied":"Copy"}</button></div></div>
                            <pre className="text-xs font-mono whitespace-pre-wrap break-words leading-relaxed text-emerald-300/90">{m.sql}</pre>
                            {m.evidence && <div className="mt-3 text-[11px] font-mono text-white/40 flex items-center gap-2"><span className="h-1 w-1 rounded-full bg-emerald-500" /> Rows {m.evidence.rows_analyzed} • {m.evidence.duration_ms}ms • {m.evidence.dataset} • {m.evidence.table}</div>}
                          </div>
                        )}
                        {m.evidence && (
                          <div className="rounded-2xl glass p-4 border border-amber-500/10 bg-gradient-to-br from-amber-500/5 to-orange-500/5">
                            <div className="font-bold flex items-center gap-2 text-xs"><Eye className="h-4 w-4 text-amber-600" /> Evidence • Verified</div>
                            <div className="mt-2 text-xs leading-relaxed">Dataset <b className="font-mono glass px-1.5 py-0.5 rounded">{m.evidence.dataset}</b> • Table <code className="glass px-2 py-1 rounded-lg border font-mono text-[11px]">{m.evidence.table}</code> • Rows {m.evidence.rows_analyzed} • {m.evidence.duration_ms}ms</div>
                            {m.evidence.trend && <div className="mt-2 text-xs">Trend: <b className="text-primary">{m.evidence.trend.trend}</b> (slope {m.evidence.trend.slope?.toFixed?.(3)} p={m.evidence.trend.p_value?.toFixed?.(3)})</div>}
                            {m.evidence.anomalies && <div className="text-xs">Anomalies: <b>{m.evidence.anomalies.count}</b> via {m.evidence.anomalies.method}</div>}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </Card>
              )}
            </div>
          ))}
          {loading && <div className="max-w-4xl mx-auto flex items-center gap-3 text-sm text-muted-foreground glass px-4 py-3 rounded-2xl shadow-premium"><Loader2 className="h-4 w-4 animate-spin text-primary" /> <span className="font-medium">Analyzing</span> • validating SQL • running computation <span className="hidden sm:inline text-xs glass px-2 py-1 rounded-full">via pgvector + read-only tx</span></div>}
          <div ref={endRef} />
        </div>

        <div className="border-t border-border/40 glass p-4 sticky bottom-0 backdrop-blur-xl">
          <div className="max-w-4xl mx-auto flex gap-3">
            <div className="flex-1 relative group">
              <Textarea value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask: Why did revenue drop in July? Compare France vs Morocco… (Shift+Enter new line)" className="min-h-[48px] max-h-[120px] resize-none pr-12 rounded-2xl shadow-premium group-focus-within:shadow-glow transition-shadow" onKeyDown={e=>{ if(e.key==="Enter" && !e.shiftKey){ e.preventDefault(); send() } }} />
              <span className="absolute right-3 top-3 text-[10px] font-mono text-muted-foreground/40 hidden sm:block glass px-1.5 py-1 rounded">↵</span>
            </div>
            <Button onClick={()=>send()} disabled={loading || !message.trim()} className="h-[48px] px-6 rounded-2xl shadow-glow shrink-0"><Send className="h-4 w-4" /></Button>
          </div>
          <div className="max-w-4xl mx-auto mt-3 flex items-center justify-between text-[11px] text-muted-foreground">
            <span className="flex items-center gap-1.5"><Shield className="h-3 w-3 text-emerald-500" /> SQL validated & read-only • Every number traceable</span>
            <span className="hidden sm:inline-flex items-center gap-1.5 glass px-2 py-1 rounded-full"><Command className="h-3 w-3" /> K to focus</span>
          </div>
        </div>
      </div>
    </div>
  )
}

function renderMarkdown(md: string){
  if(!md) return ""
  const escapeHtml = (s: string) => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;")
  let html = escapeHtml(md)
  html = html.replace(/`([^`]+)`/g,'<code class="bg-muted px-1.5 py-0.5 rounded-lg border text-xs font-mono">$1</code>')
  html = html.replace(/\*\*(.*?)\*\*/g,"<b class='font-semibold text-foreground'>$1</b>")
  html = html.replace(/\*([^*]+)\*/g,"<i>$1</i>")
  html = html.replace(/^&gt; (.*)$/gm,'<blockquote class="border-l-2 border-amber-500/30 pl-3 italic text-muted-foreground my-3 bg-amber-500/5 py-2 rounded-r-xl">$1</blockquote>')
  html = html.replace(/^- (.*)$/gm,'<li class="ml-4 list-disc">$1</li>')
  html = html.replace(/\n/g,"<br/>")
  if(html.includes("<li>")) html = html.replace(/(<li>.*<\/li>)/, '<ul class="space-y-1 my-3">$&</ul>')
  html = html.replace(/\|(.+)\|/g, (m)=>{
    const cells = m.split("|").filter(Boolean).map(c=>c.trim())
    if(cells.every(c=>/^[-:]+$/.test(c))) return ""
    if(cells.some(c=>c.includes("---"))) return ""
    return `<tr>${cells.map(c=>`<td class="border border-border/40 px-3 py-2 bg-card">${c}</td>`).join("")}</tr>`
  })
  return html
}
