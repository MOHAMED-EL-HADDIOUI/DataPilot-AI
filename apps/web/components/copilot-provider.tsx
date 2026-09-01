"use client"
import { useEffect, useState } from "react"
import { usePathname } from "next/navigation"
import { Sparkles, Compass, X, Send, Database, BarChart3, Bell, Lightbulb } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"

export function CopilotProvider({ children }: { children: React.ReactNode }){
  const [open, setOpen] = useState(false)
  const [message, setMessage] = useState("")
  const [response, setResponse] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const pathname = usePathname()
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id

  useEffect(()=>{
    const onKey = (e:KeyboardEvent)=>{
      if((e.metaKey || e.ctrlKey) && e.key.toLowerCase()==="j"){
        e.preventDefault()
        setOpen(o=>!o)
      }
      if(e.key==="Escape" && open) setOpen(false)
    }
    window.addEventListener("keydown", onKey)
    return ()=> window.removeEventListener("keydown", onKey)
  },[open])

  async function send(){
    if(!message.trim() || !orgId) return
    setLoading(true)
    setResponse(null)
    try{
      // Try to get dataset from current page context (if on chat, use selected dataset)
      let dataset_id = null
      // For now, let backend auto-pick most relevant
      const r = await fetch(`${API_URL}/api/copilot/chat`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, message, page: pathname, dataset_id }) })
      const j = await r.json()
      setResponse(j)
    }catch(e:any){
      setResponse({ content: `Error: ${e.message}` })
    } finally{ setLoading(false) }
  }

  return (
    <>
      {children}
      {/* Floating trigger */}
      <button onClick={()=>setOpen(true)} className="fixed bottom-6 right-6 h-14 w-14 rounded-full bg-gradient-to-br from-primary to-violet text-white shadow-glow grid place-items-center hover:scale-105 active:scale-95 transition-transform z-40">
        <Sparkles className="h-6 w-6" />
      </button>
      {open && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div className="absolute inset-0 bg-black/20 backdrop-blur-sm" onClick={()=>setOpen(false)} />
          <div className="relative w-full max-w-[480px] h-full glass-strong shadow-premium-xl flex flex-col animate-slide-in border-l border-border/40">
            <div className="h-[64px] px-4 border-b border-border/40 flex items-center justify-between">
              <div className="flex items-center gap-2.5"><div className="h-8 w-8 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center"><Compass className="h-4 w-4" /></div><div><div className="font-bold text-sm flex items-center gap-2">Copilot <Badge variant="glass" className="text-[10px]">Cmd+J</Badge></div><div className="text-xs text-muted-foreground">{pathname} • {orgId?.slice(0,8)}</div></div></div>
              <button onClick={()=>setOpen(false)} className="h-8 w-8 rounded-lg glass grid place-items-center"><X className="h-4 w-4" /></button>
            </div>
            <div className="p-3 border-b border-border/40 bg-muted/20">
              <div className="text-xs font-bold tracking-widest uppercase text-muted-foreground">Context</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <span className="inline-flex items-center gap-1 glass px-2.5 py-1 rounded-full text-xs"><Database className="h-3 w-3" /> Page: {pathname}</span>
                <span className="inline-flex items-center gap-1 glass px-2.5 py-1 rounded-full text-xs"><BarChart3 className="h-3 w-3" /> Auto-context</span>
                <span className="inline-flex items-center gap-1 glass px-2.5 py-1 rounded-full text-xs"><Bell className="h-3 w-3" /> Alerts</span>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {!response ? (
                <div className="text-center py-8">
                  <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center mx-auto shadow-glow"><Sparkles className="h-6 w-6" /></div>
                  <div className="font-semibold mt-3">Copilot understands this page</div>
                  <div className="text-sm text-muted-foreground mt-1">Try: “Why is this KPI down?” • “Is this dataset ready?” • “Which alerts matter?”</div>
                  <div className="mt-4 grid gap-2 text-left">
                    {["Why is this KPI down?","Is this dataset ready for production?","Which alerts are most important?"].map(q=>(
                      <button key={q} onClick={()=>{ setMessage(q); setTimeout(send, 100)}} className="rounded-xl glass p-3 text-left text-sm hover:bg-card transition-colors">{q}</button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="rounded-2xl bg-primary text-white p-4 text-sm">{message}</div>
                  <div className="rounded-2xl glass p-4">
                    <div className="flex items-center justify-between"><Badge variant="glass" className="text-xs">Trust: {response.trust_score}</Badge><Badge variant="outline" className="text-xs">{response.evidence?.rows_analyzed} rows</Badge></div>
                    <div className="prose prose-sm max-w-none mt-3 text-sm" dangerouslySetInnerHTML={{ __html: response.content?.replace(/\n/g,"<br/>") || "" }} />
                    {response.evidence_graph && <div className="mt-3 text-xs font-mono bg-muted/20 rounded-xl p-3 border">Evidence: {response.evidence_graph.nodes.map((n:any)=>n.label).join(" → ")}</div>}
                  </div>
                </div>
              )}
              {loading && <div className="text-sm text-muted-foreground">Thinking…</div>}
            </div>
            <div className="p-4 border-t border-border/40 glass">
              <div className="flex gap-2">
                <Textarea value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask copilot… (Shift+Enter new line)" className="min-h-[44px] flex-1" onKeyDown={e=>{ if(e.key==="Enter" && !e.shiftKey){ e.preventDefault(); send() } }} />
                <Button onClick={send} disabled={loading || !message.trim()} className="h-[44px] px-5 rounded-xl"><Send className="h-4 w-4" /></Button>
              </div>
              <div className="text-[11px] text-muted-foreground mt-2">Copilot is context-aware • Every answer traceable • Cmd+J to close</div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
