"use client"
import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Search, Command, ArrowRight, Sparkles, Database, BarChart3, Bell, Lightbulb, FileText } from "lucide-react"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"

export function CommandPalette(){
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState("")
  const [results, setResults] = useState<any[]>([])
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const router = useRouter()

  useEffect(()=>{
    const onKey = (e:KeyboardEvent)=>{
      if((e.metaKey || e.ctrlKey) && e.key.toLowerCase()==="k"){
        e.preventDefault()
        setOpen(o=>!o)
      }
      if(e.key==="Escape") setOpen(false)
    }
    window.addEventListener("keydown", onKey)
    return ()=> window.removeEventListener("keydown", onKey)
  },[])

  useEffect(()=>{
    if(!q || q.length<2 || !orgId) { setResults([]); return }
    const t = setTimeout(async()=>{
      try{
        const r = await fetch(`${API_URL}/api/search?q=${encodeURIComponent(q)}&organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
        if(r.ok){ const j=await r.json(); setResults(j.results||[]) }
      }catch{}
    }, 300)
    return ()=> clearTimeout(t)
  },[q, orgId, token])

  const commands = [
    { label:"Ask DataPilot", icon: Sparkles, action:()=>{ setOpen(false); router.push("/chat") } },
    { label:"Open Alerts", icon: Bell, action:()=>{ setOpen(false); router.push("/alerts") } },
    { label:"Create Alert", icon: Bell, action:()=>{ setOpen(false); router.push("/alerts") } },
    { label:"Upload Dataset", icon: Database, action:()=>{ setOpen(false); router.push("/catalog") } },
    { label:"Open Dashboard Builder", icon: BarChart3, action:()=>{ setOpen(false); router.push("/dashboard/builder") } },
    { label:"Run Data Detective", icon: Search, action:()=>{ setOpen(false); router.push("/insights") } },
  ]
  const filteredCommands = q ? commands.filter(c=>c.label.toLowerCase().includes(q.toLowerCase())) : commands

  if(!open) return null
  return (
    <div className="fixed inset-0 z-50 grid place-items-start pt-[20vh] p-4 bg-black/20 backdrop-blur-sm" onClick={()=>setOpen(false)}>
      <div className="w-full max-w-[640px] mx-auto rounded-2xl glass-strong shadow-premium-xl border border-border/40 overflow-hidden animate-scale-in" onClick={e=>e.stopPropagation()}>
        <div className="flex items-center gap-3 px-4 py-3 border-b border-border/40">
          <Search className="h-4 w-4 text-muted-foreground" />
          <input autoFocus value={q} onChange={e=>setQ(e.target.value)} placeholder="Search datasets, dashboards, alerts, insights… or type a command" className="flex-1 bg-transparent outline-none text-sm placeholder:text-muted-foreground/60" />
          <span className="hidden sm:inline-flex items-center gap-1 glass px-2 py-1 rounded-full text-xs"><Command className="h-3 w-3" />K</span>
        </div>
        <div className="max-h-[380px] overflow-y-auto p-2">
          {q && results.length>0 && (
            <div>
              <div className="text-[11px] font-bold tracking-widest uppercase text-muted-foreground px-2 py-1">Search results</div>
              {results.map((r:any)=>(
                <button key={r.id+r.type} onClick={()=>{ setOpen(false); router.push(r.url) }} className="w-full text-left flex items-center gap-3 px-3 py-2.5 rounded-xl hover:bg-muted transition-colors">
                  <div className="h-8 w-8 rounded-lg bg-muted grid place-items-center"><Search className="h-4 w-4" /></div>
                  <div className="flex-1 min-w-0"><div className="text-sm font-medium truncate">{r.title}</div><div className="text-xs text-muted-foreground truncate">{r.description} • {r.type}</div></div>
                  <ArrowRight className="h-3 w-3 text-muted-foreground" />
                </button>
              ))}
            </div>
          )}
          <div className="mt-2">
            <div className="text-[11px] font-bold tracking-widest uppercase text-muted-foreground px-2 py-1">Commands</div>
            {filteredCommands.map(c=>(
              <button key={c.label} onClick={c.action} className="w-full text-left flex items-center gap-3 px-3 py-2.5 rounded-xl hover:bg-muted transition-colors">
                <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center"><c.icon className="h-4 w-4" /></div>
                <span className="text-sm font-medium">{c.label}</span>
              </button>
            ))}
          </div>
          <div className="p-3 text-xs text-muted-foreground border-t border-border/40 mt-2">Press <kbd className="glass px-1.5 py-0.5 rounded border font-mono">ESC</kbd> to close • <kbd className="glass px-1.5 py-0.5 rounded border font-mono">↵</kbd> to select</div>
        </div>
      </div>
    </div>
  )
}
