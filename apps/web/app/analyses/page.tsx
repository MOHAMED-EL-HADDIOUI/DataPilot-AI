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
import { History, Star, Eye, Trash2, Play, Copy, Clock } from "lucide-react"

export default function AnalysesPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [list, setList] = useState<any[]>([])

  useEffect(()=>{ if(orgId) load() },[orgId])
  async function load(){
    const r = await fetch(`${API_URL}/api/analyses?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setList(await r.json())
  }
  async function rerun(id:string){
    const r = await fetch(`${API_URL}/api/analyses/${id}/run`, { method:"POST", headers:{ Authorization:`Bearer ${token}` } })
    const j = await r.json()
    alert(j.success ? `Reran: ${JSON.stringify(j.result).slice(0,200)}` : j.detail)
    load()
  }
  async function remove(id:string){
    if(!confirm("Delete?")) return
    await fetch(`${API_URL}/api/analyses/${id}`, { method:"DELETE", headers:{ Authorization:`Bearer ${token}` } })
    load()
  }

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass"><Link href="/login" className="text-primary">Sign in →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Ask AI</Link>
            <Link href="/analyses" className="px-4 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow">Analyses</Link>
            <Link href="/alerts" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Alerts</Link>
            <Link href="/insights" className="px-4 py-1.5 rounded-full text-sm hover:bg-card">Insights</Link>
          </nav>
          <div className="ml-auto flex items-center gap-2"><ThemeToggle /><Badge variant="glass">{list.length} saved</Badge></div>
        </div>
      </header>

      <div className="relative mx-auto max-w-7xl px-6 py-8 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-[28px] font-bold tracking-tight flex items-center gap-3" style={{ fontFamily:"var(--font-heading)" }}><div className="h-9 w-9 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><History className="h-5 w-5" /></div> Saved Analyses</h1>
            <p className="text-sm text-muted-foreground mt-1">Re-executable analyses — SQL + chart + evidence, not screenshots</p>
          </div>
          <Link href="/chat"><Button>New Analysis <Play className="ml-2 h-4 w-4" /></Button></Link>
        </div>

        <div className="grid gap-4">
          {list.map(a=>(
            <Card key={a.id} className="hover:shadow-premium-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-[15px] flex items-center gap-2">{a.title} {a.is_favorite && <Star className="h-3 w-3 fill-amber-500 text-amber-500" />}</CardTitle>
                    <CardDescription className="mt-1">Q: {a.question} • {new Date(a.created_at).toLocaleString()} • views {a.view_count}</CardDescription>
                  </div>
                  <div className="flex gap-1">
                    <Button size="sm" onClick={()=>rerun(a.id)} className="h-7 text-xs"><Play className="h-3 w-3 mr-1" /> Rerun</Button>
                    <Button size="sm" variant="outline" onClick={()=>navigator.clipboard.writeText(a.sql)} className="h-7 text-xs"><Copy className="h-3 w-3 mr-1" /> SQL</Button>
                    <Button size="sm" variant="ghost" onClick={()=>remove(a.id)} className="h-7 text-xs text-red-600"><Trash2 className="h-3 w-3" /></Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="text-xs font-mono bg-muted/20 rounded-xl p-3 border overflow-x-auto">{a.sql || "no sql"}</div>
                <div className="flex gap-2"><Badge variant="outline" className="text-xs">{a.dataset_id?.slice(0,8) || "no dataset"}</Badge><Badge variant="glass" className="text-xs flex items-center gap-1"><Clock className="h-3 w-3" /> {new Date(a.updated_at).toLocaleDateString()}</Badge><Badge variant="glass" className="text-xs">{a.chart_spec?.type || "no chart"}</Badge></div>
              </CardContent>
            </Card>
          ))}
          {!list.length && <Card className="p-12 text-center glass"><History className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-3">No saved analyses</div><div className="text-sm text-muted-foreground">Save from Chat — every analysis is re-executable against current data.</div><Link href="/chat" className="mt-4 inline-block"><Button>Ask AI</Button></Link></Card>}
        </div>
      </div>
    </div>
  )
}
