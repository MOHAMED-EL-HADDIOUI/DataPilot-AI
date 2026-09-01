"use client"
import { useEffect, useState } from "react"
import { useParams } from "next/navigation"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { ArrowLeft, Check, Database } from "lucide-react"

export default function InvestigationDetail(){
  const params = useParams()
  const id = params.id as string
  const { token } = useAuthStore()
  const [data, setData] = useState<any>(null)

  useEffect(()=>{ if(id) load() },[id])
  async function load(){
    const r = await fetch(`${API_URL}/api/investigations/${id}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setData(await r.json())
  }

  if(!data) return <div className="p-10">Loading…</div>

  return (
    <div className="min-h-screen bg-background">
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20 flex items-center px-6 gap-4"><Link href="/investigations" className="flex items-center gap-2"><ArrowLeft className="h-4 w-4" /> Back</Link><Badge variant="glass" className="ml-auto">Trust {data.trust_score}</Badge><ThemeToggle /></header>
      <div className="mx-auto max-w-5xl px-6 py-8 space-y-6">
        <div><h1 className="text-xl font-bold">{data.question}</h1><div className="text-sm text-muted-foreground">{data.status} • {data.trust_score}</div></div>
        <div className="grid gap-4">
          {data.steps?.map((s:any)=>(
            <Card key={s.id} className="overflow-hidden">
              <CardHeader className="pb-2"><CardTitle className="text-sm flex items-center gap-2"><span className="h-6 w-6 rounded-full bg-primary text-white grid place-items-center text-xs">{s.order}</span> {s.title} <Badge variant="outline" className="ml-auto text-xs">{s.evidence?.duration_ms}ms</Badge></CardTitle></CardHeader>
              <CardContent className="space-y-2">
                <div className="text-sm">{s.finding}</div>
                <pre className="text-xs font-mono bg-[#070B1F] text-emerald-300 rounded-xl p-3 overflow-x-auto">{s.sql}</pre>
                <div className="text-xs text-muted-foreground">Evidence: {JSON.stringify(s.evidence).slice(0,300)}</div>
              </CardContent>
            </Card>
          ))}
        </div>
        <Card className="p-4">
          <div className="font-semibold text-sm">Evidence Graph</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {data.evidence_graph?.nodes?.map((n:any)=><Badge key={n.id} variant="glass" className="text-xs">{n.label}</Badge>)}
          </div>
          <div className="text-xs font-mono mt-2">{data.evidence_graph?.edges?.map((e:any)=>`${e.from.slice(0,4)}→${e.to.slice(0,4)}`).join(" • ")}</div>
        </Card>
      </div>
    </div>
  )
}
