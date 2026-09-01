"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Search, Plus, Eye, Compass } from "lucide-react"

export default function InvestigationsPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [list, setList] = useState<any[]>([])
  const [question, setQuestion] = useState("Why did revenue decline?")
  const [loading, setLoading] = useState(false)

  useEffect(()=>{ if(orgId) load() },[orgId])
  async function load(){
    const r = await fetch(`${API_URL}/api/investigations?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } })
    if(r.ok) setList(await r.json())
  }
  async function create(){
    if(!question.trim() || !orgId) return
    setLoading(true)
    const r = await fetch(`${API_URL}/api/investigations`, { method:"POST", headers:{ "Content-Type":"application/json", Authorization:`Bearer ${token}` }, body: JSON.stringify({ organization_id: orgId, question }) })
    if(r.ok){ setQuestion(""); load() }
    setLoading(false)
  }

  if(!token) return <div className="p-10"><Link href="/login" className="text-primary">Sign in</Link></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20"><div className="mx-auto max-w-7xl px-6 flex items-center h-full gap-4"><Link href="/"><DataPilotLogo size={28} withWordmark /></Link><nav className="hidden lg:flex gap-1 ml-8 p-1 rounded-full glass-subtle"><Link href="/investigations" className="px-4 py-1.5 rounded-full bg-gradient-to-br from-primary to-violet text-white">Investigations</Link><Link href="/chat" className="px-4 py-1.5 rounded-full hover:bg-card text-sm">Chat</Link></nav><div className="ml-auto"><ThemeToggle /></div></div></header>
      <div className="relative mx-auto max-w-5xl px-6 py-8 space-y-6">
        <div className="flex items-center justify-between">
          <div><h1 className="text-[28px] font-bold" style={{ fontFamily:"var(--font-heading)" }}>Investigations</h1><p className="text-sm text-muted-foreground">Durable multi-step investigations with evidence graph</p></div>
          <Badge variant="glass">{list.length} investigations</Badge>
        </div>
        <Card className="p-4 flex gap-2">
          <Input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Why did revenue decline?" className="flex-1" />
          <Button onClick={create} disabled={loading} className="shadow-glow"><Plus className="h-4 w-4 mr-1" /> Investigate</Button>
        </Card>
        <div className="grid gap-3">
          {list.map((inv:any)=>(
            <Link key={inv.id} href={`/investigations/${inv.id}`}>
              <Card className="hover:shadow-premium-lg transition-shadow p-4 flex items-center justify-between">
                <div><div className="font-semibold text-sm">{inv.question}</div><div className="text-xs text-muted-foreground">{new Date(inv.created_at).toLocaleString()} • Trust {inv.trust_score} • {inv.status}</div></div>
                <Badge variant={inv.trust_score==="HIGH"?"success":"warning"}>{inv.trust_score}</Badge>
              </Card>
            </Link>
          ))}
          {!list.length && <Card className="p-12 text-center glass"><Search className="h-10 w-10 mx-auto text-muted-foreground" /><div className="font-semibold mt-3">No investigations yet</div><div className="text-sm text-muted-foreground">Create one: “Why did revenue decline?”</div></Card>}
        </div>
      </div>
    </div>
  )
}
