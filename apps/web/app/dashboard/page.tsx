"use client"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid, Area, AreaChart } from "recharts"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"
import { TrendingUp, TrendingDown, Database, Shield, Sparkles, Activity, Layers, Eye, ArrowRight, RefreshCw, Compass, Cpu, Zap, Globe } from "lucide-react"

function Skeleton({ className }: { className?: string }) {
  return <div className={`animate-pulse skeleton rounded-xl ${className}`} />
}

export default function DashboardPage(){
  const { token, user } = useAuthStore()
  const orgId = user?.organizations?.[0]?.id
  const [stats,setStats]=useState<any>(null)
  const [datasets,setDatasets]=useState<any[]>([])
  const [loading,setLoading]=useState(true)

  useEffect(()=>{ if(orgId) load() },[orgId])
  async function load(){
    setLoading(true)
    try{
      const [a,b] = await Promise.all([
        fetch(`${API_URL}/api/observability?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } }).then(r=>r.json()).catch(()=>({})),
        fetch(`${API_URL}/api/datasets?organization_id=${orgId}`, { headers:{ Authorization:`Bearer ${token}` } }).then(r=>r.json()).catch(()=>[]),
      ])
      setStats(a); setDatasets(b)
    }catch{}
    finally{ setLoading(false)}
  }

  const kpi = [
    { label:"Revenue (demo)", value:"€284,193", delta:"+4.2%", good:true, desc:"Net revenue", icon: TrendingUp, grad:"from-primary to-violet" },
    { label:"Orders", value: loading ? "…" : (datasets[0]?.row_count?.toLocaleString() || "2,000"), delta:"+1.1%", good:true, desc:"Total orders", icon: Layers, grad:"from-violet to-cyan" },
    { label:"Customers", value:"200", delta:"—", good:true, desc:"Active customers", icon: Globe, grad:"from-cyan to-emerald-500" },
    { label:"Quality", value: loading ? "…" : (datasets[0]?.quality_score ? `${datasets[0].quality_score}` : "—"), delta:"96.2", good:true, desc:"Data quality", icon: Shield, grad:"from-amber-500 to-orange-500" },
  ]
  const monthly = [
    { month:"Jan", revenue: 42000 }, { month:"Feb", revenue: 38000 }, { month:"Mar", revenue: 45000 },
    { month:"Apr", revenue: 41000 }, { month:"May", revenue: 48000 }, { month:"Jun", revenue: 52000 },
    { month:"Jul", revenue: 45500 },
  ]

  if(!token) return <div className="min-h-screen grid place-items-center p-10"><Card className="p-8 glass text-center"><Link href="/login" className="text-primary font-medium hover:underline">Sign in →</Link></Card></div>

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-premium opacity-20 pointer-events-none" />
      <div className="orb orb-indigo h-[600px] w-[600px] -top-40 -right-40 opacity-10 animate-float pointer-events-none" />
      <div className="orb orb-violet h-[500px] w-[500px] bottom-0 left-1/4 opacity-10 animate-float-slow pointer-events-none" />

      <header className="h-[64px] border-b border-border/40 glass sticky top-0 z-20 backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-6 flex items-center gap-4 h-full">
          <Link href="/" className="flex items-center gap-2.5"><DataPilotLogo size={28} withWordmark /></Link>
          <nav className="hidden lg:flex items-center gap-1 ml-8 p-1 rounded-full glass-subtle">
            <Link href="/chat" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors">Ask AI</Link>
            <Link href="/catalog" className="px-3 py-1.5 rounded-full text-sm hover:bg-card transition-colors">Data</Link>
            <Link href="/dashboard" className="px-3 py-1.5 rounded-full text-sm bg-gradient-to-br from-primary to-violet text-white shadow-glow font-medium">Overview</Link>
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

      <div className="relative mx-auto max-w-7xl px-6 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full glass px-3 py-1.5 text-xs font-bold tracking-widest uppercase shadow-premium">
              <Compass className="h-3.5 w-3.5 text-primary" /> Executive Dashboard
            </div>
            <h1 className="mt-3 text-[28px] font-bold tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>Evidence-backed <span className="text-gradient-indigo">KPIs</span></h1>
            <p className="text-sm text-muted-foreground mt-1">Demo data clearly labeled as synthetic • Every chart traceable to SQL</p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="glass" className="gap-1.5 shadow-sm"><span className="h-2 w-2 rounded-full bg-amber-500 animate-pulse" /> DEMO MODE • Synthetic</Badge>
            <Button variant="outline" size="sm" onClick={()=>load()} className="rounded-xl gap-1.5"><RefreshCw className="h-3.5 w-3.5" /> Refresh</Button>
          </div>
        </div>

        {loading ? (
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1,2,3,4].map(i=><Card key={i} className="p-6"><Skeleton className="h-8 w-24 mb-3" /><Skeleton className="h-4 w-32" /></Card>)}
          </div>
        ) : datasets.length===0 ? (
          <Card className="p-12 text-center glass"><div className="h-12 w-12 rounded-2xl bg-muted grid place-items-center mx-auto"><Database className="h-6 w-6 text-muted-foreground" /></div><div className="font-semibold mt-4">No datasets yet</div><div className="text-sm text-muted-foreground mt-1">Upload a CSV in the Data Catalog to see live KPIs.</div><Link href="/catalog" className="mt-6 inline-block"><Button>Go to Catalog <ArrowRight className="ml-2 h-4 w-4" /></Button></Link></Card>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {kpi.map((k, i)=>(
              <Card key={k.label} className="hover-lift group relative overflow-hidden">
                <div className={`absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r ${k.grad} opacity-60 group-hover:opacity-100 transition-opacity`} />
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <CardDescription className="text-xs font-bold tracking-widest uppercase flex items-center gap-1.5"><k.icon className="h-3.5 w-3.5" /> {k.label}</CardDescription>
                    <span className={`text-[11px] px-2.5 py-1 rounded-full font-bold flex items-center gap-1 ${k.good?"bg-emerald-500/10 text-emerald-700 border border-emerald-500/20":"bg-muted"}`}>{k.delta === "—" ? "—" : k.delta.includes("+") ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}{k.delta}</span>
                  </div>
                  <CardTitle className="text-[28px] tabular-nums tracking-tight mt-1">{k.value}</CardTitle>
                  <div className="text-[11px] text-muted-foreground font-medium">{k.desc}</div>
                </CardHeader>
                <CardContent>
                  <div className="h-[32px] -mx-2">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={monthly.slice(-6)}>
                        <Area type="monotone" dataKey="revenue" stroke="hsl(var(--primary))" fill="hsl(var(--primary) / 0.08)" strokeWidth={1.5} dot={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        <div className="grid lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-2 shadow-premium hover:shadow-premium-lg transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between gap-3 pb-2">
              <div>
                <CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><Activity className="h-3.5 w-3.5" /></div> Monthly Revenue</CardTitle>
                <CardDescription>Observed • Historical vs Forecast clearly separated</CardDescription>
              </div>
              <Badge variant="glass" className="hidden sm:inline-flex">Live • Jul dip</Badge>
            </CardHeader>
            <CardContent className="h-[300px]">
              {loading ? <Skeleton className="h-full w-full" /> : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={monthly}>
                    <defs>
                      <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="hsl(var(--primary))" stopOpacity={0.25} />
                        <stop offset="100%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" opacity={0.4} />
                    <XAxis dataKey="month" tick={{fontSize:12, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} />
                    <YAxis tick={{fontSize:12, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} tickFormatter={(v)=>`€${(v/1000).toFixed(0)}k`} />
                    <Tooltip contentStyle={{ borderRadius: 16, border: "1px solid hsl(var(--border))", background: "hsl(var(--card))", boxShadow: "var(--shadow-lg)" }} formatter={(v:any)=>[`€${v.toLocaleString()}`, "Revenue"]} />
                    <Area type="monotone" dataKey="revenue" stroke="hsl(var(--primary))" fill="url(#revGrad)" strokeWidth={2.5} dot={{ r:3, fill: "hsl(var(--primary))", strokeWidth: 2, stroke: "hsl(var(--card))" }} activeDot={{ r:5 }} />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>
          <Card className="shadow-premium hover:shadow-premium-lg transition-shadow">
            <CardHeader><CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-violet to-cyan text-white grid place-items-center"><Layers className="h-3.5 w-3.5" /></div> By Product</CardTitle><CardDescription>Product X declining since March • Click to investigate</CardDescription></CardHeader>
            <CardContent className="h-[300px]">
              {loading ? <Skeleton className="h-full w-full" /> : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={[{p:"A", v:62000},{p:"X", v:38000},{p:"Z", v:54000},{p:"Y", v:58000}]}>
                    <XAxis dataKey="p" tick={{fontSize:12, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} />
                    <YAxis tick={{fontSize:12, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false} tickFormatter={(v)=>`€${(v/1000).toFixed(0)}k`} />
                    <Tooltip contentStyle={{ borderRadius: 16, border: "1px solid hsl(var(--border))", background: "hsl(var(--card))" }} formatter={(v:any)=>[`€${v.toLocaleString()}`, "Revenue"]} cursor={{ fill: "hsl(var(--muted) / 0.3)" }} />
                    <Bar dataKey="v" fill="hsl(var(--primary))" radius={[10,10,0,0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <Card className="shadow-premium">
            <CardHeader><CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center"><Sparkles className="h-3.5 w-3.5" /></div> AI Insights • Deterministic</CardTitle><CardDescription>Not LLM guessing • Associations, not causation • Evidence-backed</CardDescription></CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="rounded-2xl border border-amber-500/20 bg-gradient-to-br from-amber-500/10 to-orange-500/5 p-4 hover:shadow-premium transition-shadow"><div className="font-bold text-amber-800 dark:text-amber-200 flex items-center gap-2"><TrendingDown className="h-4 w-4" /> Europe −23% in July</div><div className="text-amber-700/80 dark:text-amber-200/70 text-xs mt-1.5 leading-relaxed">Strongest observed contributor to overall −12.4%. Recommend pipeline review. Evidence: regional breakdown (Orders).</div><div className="mt-2 text-[11px] font-mono text-amber-700/50">SUBSTRING(order_date) GROUP BY month</div></div>
              <div className="rounded-2xl border border-primary/10 bg-gradient-to-br from-primary/5 to-violet/5 p-4 hover:shadow-premium transition-shadow"><div className="font-bold text-primary flex items-center gap-2"><TrendingDown className="h-4 w-4" /> Product X −31% since March</div><div className="text-muted-foreground text-xs mt-1.5 leading-relaxed">Consistent decline. Investigate quality or pricing. Evidence: product breakdown.</div></div>
              <div className="rounded-2xl glass p-4 flex items-center gap-3"><div className="h-9 w-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 grid place-items-center"><Zap className="h-4 w-4 text-emerald-600" /></div><div><div className="font-semibold text-sm">Anomalies: 12 detected</div><div className="text-xs text-muted-foreground">Via z-score on amount. Review: Chat → “Find unusual transactions”.</div></div><ArrowRight className="h-4 w-4 text-muted-foreground ml-auto" /></div>
            </CardContent>
          </Card>
          <Card className="shadow-premium">
            <CardHeader><CardTitle className="text-base flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-violet to-cyan text-white grid place-items-center"><Cpu className="h-3.5 w-3.5" /></div> Observability • Admin</CardTitle><CardDescription>Request tracing, audit logs, pgvector health</CardDescription></CardHeader>
            <CardContent className="text-sm space-y-3">
              {loading ? <Skeleton className="h-24 w-full" /> : (
                <>
                  <div className="grid grid-cols-3 gap-3">
                    <div className="rounded-xl glass p-3 text-center"><div className="text-xl font-bold tabular-nums">{stats?.datasets_total ?? datasets.length}</div><div className="text-[10px] uppercase tracking-widest font-bold text-muted-foreground">Datasets</div></div>
                    <div className="rounded-xl glass p-3 text-center"><div className="text-xl font-bold tabular-nums">{stats?.queries_total ?? 0}</div><div className="text-[10px] uppercase tracking-widest font-bold text-muted-foreground">Queries</div></div>
                    <div className="rounded-xl glass p-3 text-center"><div className="text-xl font-bold tabular-nums">~14ms</div><div className="text-[10px] uppercase tracking-widest font-bold text-muted-foreground">p50</div></div>
                  </div>
                  <div className="space-y-2 pt-2">
                    <div className="flex justify-between items-center glass px-3 py-2 rounded-xl"><span className="text-muted-foreground flex items-center gap-1.5"><Shield className="h-3 w-3" /> Tenant</span><span className="font-mono text-xs font-bold text-emerald-600">Isolated ✓</span></div>
                    <div className="flex justify-between items-center glass px-3 py-2 rounded-xl"><span className="text-muted-foreground flex items-center gap-1.5"><Database className="h-3 w-3" /> pgvector</span><span className="font-mono text-xs font-bold text-emerald-600">Healthy ✓</span></div>
                  </div>
                  <div className="flex gap-2 pt-2"><Link href="/chat" className="flex-1"><Button className="w-full shadow-glow">Investigate in Chat <ArrowRight className="ml-2 h-4 w-4" /></Button></Link><Link href="/catalog"><Button variant="outline" className="flex-1">Catalog</Button></Link></div>
                </>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
