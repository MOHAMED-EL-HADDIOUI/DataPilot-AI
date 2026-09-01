"use client"
import { useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Compass, Database, BarChart3, Bell, Lightbulb, Send, Sparkles } from "lucide-react"

export default function CopilotPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [message, setMessage] = useState("Why did revenue fall?")
  const [context, setContext] = useState<any>(null)
  const [response, setResponse] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  async function loadContext(){
    if(!orgId) return
    const r = await fetch(`${API_URL}/api/copilot/context`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, page:"/copilot", dataset_id: null }) })
    if(r.ok) setContext(await r.json())
  }
  async function send(){
    if(!message.trim() || !orgId) return
    setLoading(true)
    try{
      const r = await fetch(`${API_URL}/api/copilot/chat`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, message, page:"/copilot" }) })
      const j = await r.json()
      setResponse(j)
    }catch(e:any){ setResponse({ content: `Error: ${e.message}` }) } finally{ setLoading(false)}
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20 flex items-center px-6 gap-4">
        <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
        <Badge variant="glass" className="hidden sm:inline-flex gap-1"><Compass className="h-3 w-3" /> Copilot</Badge>
        <div className="ml-auto flex items-center gap-2"><span className="text-xs text-muted-foreground hidden sm:inline">Model • ● Live</span><ThemeToggle /></div>
      </header>
      <div className="flex-1 grid lg:grid-cols-12 gap-0">
        <div className="lg:col-span-4 border-r border-border/40 bg-muted/10 p-4 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div className="font-bold text-sm">Context</div>
            <Button size="sm" variant="outline" onClick={loadContext} className="h-7 text-xs">Refresh</Button>
          </div>
          <Card className="p-4">
            <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground">Dataset</div>
            <div className="mt-2 text-sm font-medium flex items-center gap-2"><Database className="h-4 w-4 text-primary" /> {context?.dataset?.name || "Auto-picked"} <Badge variant="outline" className="ml-auto text-xs">{context?.dataset?.row_count || "—"} rows</Badge></div>
            <div className="text-xs text-muted-foreground mt-1">Table {context?.dataset?.table || "—"}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground">Metrics</div>
            <div className="mt-2 space-y-1">
              {(context?.metrics || []).slice(0,5).map((m:any)=><div key={m.id} className="text-xs glass px-2 py-1.5 rounded-lg flex items-center justify-between"><span>{m.name}</span><span className="font-mono text-[10px]">{m.expression.slice(0,20)}</span></div>)}
              {!context?.metrics?.length && <div className="text-xs text-muted-foreground">No metrics</div>}
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground">Alerts & Insights</div>
            <div className="mt-2 space-y-1">
              {(context?.alerts || []).map((a:any)=><div key={a.id} className="text-xs glass px-2 py-1 rounded-lg flex items-center gap-1"><Bell className="h-3 w-3 text-amber-500" /> {a.name}</div>)}
              {(context?.insights || []).map((i:any)=><div key={i.id} className="text-xs glass px-2 py-1 rounded-lg flex items-center gap-1"><Lightbulb className="h-3 w-3 text-violet-500" /> {i.title}</div>)}
              {!context?.alerts?.length && !context?.insights?.length && <div className="text-xs text-muted-foreground">No active alerts/insights</div>}
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground">Filters</div>
            <div className="mt-2 text-xs font-mono bg-muted/20 rounded-xl p-3 border">{JSON.stringify(context?.filters || {}, null, 2) || "{}"}</div>
          </Card>
        </div>
        <div className="lg:col-span-8 flex flex-col">
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {!response ? (
              <div className="max-w-2xl mx-auto text-center py-12">
                <div className="h-14 w-14 rounded-2xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center mx-auto shadow-glow"><Sparkles className="h-7 w-7" /></div>
                <h1 className="mt-4 text-[22px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>DataPilot Copilot</h1>
                <p className="text-sm text-muted-foreground mt-2">Context-aware • Every answer with evidence • Trust scored</p>
                <div className="mt-6 grid gap-2 text-left">
                  {["Why did revenue fall?","Is this dataset ready for production?","Which alerts are most important?"].map(q=>(
                    <button key={q} onClick={()=>setMessage(q)} className="rounded-xl glass p-3 text-left text-sm hover:bg-card">{q}</button>
                  ))}
                </div>
              </div>
            ) : (
              <Card className="max-w-3xl mx-auto">
                <CardHeader><CardTitle className="text-sm flex items-center gap-2"><Sparkles className="h-4 w-4 text-primary" /> Copilot</CardTitle><div className="flex gap-2"><Badge variant="glass" className="text-xs">Trust: {response.trust_score}</Badge><Badge variant="outline" className="text-xs">{response.evidence?.rows_analyzed} rows</Badge></div></CardHeader>
                <CardContent className="space-y-3">
                  <div className="rounded-xl bg-primary text-white p-3 text-sm">You: {message}</div>
                  <div className="prose prose-sm max-w-none text-sm" dangerouslySetInnerHTML={{ __html: response.content?.replace(/\n/g,"<br/>") || "" }} />
                  {response.evidence_graph && <div className="text-xs font-mono bg-muted/20 rounded-xl p-3 border">Evidence Graph: {response.evidence_graph.nodes.map((n:any)=>n.label).join(" → ")}</div>}
                  {response.sql && <pre className="text-xs font-mono bg-[#070B1F] text-emerald-300 rounded-xl p-3 overflow-x-auto">{response.sql}</pre>}
                </CardContent>
              </Card>
            )}
            {loading && <div className="text-sm text-muted-foreground text-center">Thinking…</div>}
          </div>
          <div className="p-4 border-t border-border/40 glass sticky bottom-0">
            <div className="max-w-3xl mx-auto flex gap-2">
              <Textarea value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask a follow-up… (Shift+Enter new line)" className="flex-1 min-h-[44px]" onKeyDown={e=>{ if(e.key==="Enter" && !e.shiftKey){ e.preventDefault(); send() } }} />
              <Button onClick={send} disabled={loading || !message.trim()} className="h-[44px] px-6 rounded-xl"><Send className="h-4 w-4" /></Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
