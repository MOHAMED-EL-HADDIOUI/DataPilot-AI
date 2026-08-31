"use client"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ArrowRight, Shield, Database, BarChart3, Brain, Search, Sparkles, Lock, Activity, FileText, Zap, Compass, Radio, Layers, Eye, Check, Play, Star, ChevronRight, TrendingUp, Globe, Cpu } from "lucide-react"
import { useAuthStore } from "@/lib/store"
import { ThemeToggle } from "@/components/theme-toggle"
import { DataPilotLogo } from "@/components/logo"
import { DemoVideo } from "@/components/demo-video"

export default function LandingPage() {
  const { token } = useAuthStore()
  return (
    <div className="flex flex-col min-h-screen bg-background overflow-clip">
      {/* Nav — premium glass */}
      <header className="sticky top-0 z-50 w-full glass-strong border-b border-border/40">
        <div className="mx-auto max-w-[1280px] px-6 flex h-[64px] items-center justify-between gap-6">
          <Link href="/" className="flex items-center group">
            <DataPilotLogo size={34} withWordmark />
          </Link>
          <nav className="hidden lg:flex items-center gap-1 text-[13px] font-medium p-1 rounded-full glass-subtle">
            {[
              ["Features", "#features"],
              ["Demo", "#demo"],
              ["Alerts", "/alerts"],
              ["Insights", "/insights"],
              ["Brief", "/brief"],
            ].map(([label, href]) => (
              <a key={href} href={href} className="rounded-full px-4 py-1.5 text-muted-foreground hover:text-foreground hover:bg-card transition-[color,background] duration-200 ease-out">
                {label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <div className="hidden sm:flex items-center gap-2">
              {token ? (
                <Link href="/chat"><Button className="shadow-glow">Open App <ArrowRight className="ml-2 h-4 w-4" /></Button></Link>
              ) : (
                <>
                  <Link href="/login" className="hidden lg:inline-flex text-sm font-medium px-4 py-2 rounded-xl hover:bg-muted transition-colors">Sign in</Link>
                  <Link href="/register"><Button>Start analyzing <ArrowRight className="ml-2 h-4 w-4" /></Button></Link>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Hero — mesh + orbs + 3D */}
      <section className="relative overflow-hidden">
        {/* Premium mesh background */}
        <div className="absolute inset-0 bg-gradient-to-b from-background via-background to-muted/20" />
        <div className="absolute inset-0 bg-grid-premium" />
        {/* Orbs */}
        <div className="orb orb-indigo h-[720px] w-[720px] -top-[200px] -right-[200px] animate-float" />
        <div className="orb orb-violet h-[600px] w-[600px] top-[20%] -left-[200px] animate-float-slow" />
        <div className="orb orb-cyan h-[500px] w-[500px] top-[40%] right-[10%] opacity-30 animate-float" style={{ animationDelay: "2s" }} />
        <div className="orb orb-amber h-[400px] w-[400px] bottom-[10%] left-[30%] opacity-20 animate-float-slow" style={{ animationDelay: "1s" }} />

        {/* Grain */}
        <div className="absolute inset-0 opacity-[0.015] pointer-events-none" style={{ backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.4'/%3E%3C/svg%3E")` }} />

        <div className="relative mx-auto max-w-[1280px] px-6 pt-12 pb-16 sm:pt-20 sm:pb-20">
          <div className="grid lg:grid-cols-12 gap-10 lg:gap-8 items-start">
            {/* Left copy */}
            <div className="lg:col-span-5 pt-2">
              <div className="inline-flex items-center gap-2 rounded-full glass px-3.5 py-1.5 text-xs font-medium shadow-premium">
                <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse shadow-glow" />
                <span className="text-foreground/80">Secure • Evidence-backed • No hallucinations</span>
                <span className="hidden sm:inline-flex items-center gap-1 ml-1 rounded-full bg-gradient-to-r from-amber-500 to-orange-500 text-white px-2.5 py-0.5 text-[10px] font-bold tracking-widest shadow-sm">SOC2 READY</span>
              </div>
              <h1 className="mt-6 text-[36px] sm:text-[48px] font-bold leading-[0.9] tracking-[-0.04em]">
                <span className="block text-foreground" style={{ fontFamily: "var(--font-heading)" }}>Ask your data.</span>
                <span className="block text-gradient-indigo pb-2 animate-gradient" style={{ fontFamily: "var(--font-display, var(--font-heading))" }}>Understand your business.</span>
              </h1>
              <p className="mt-5 text-[16px] leading-[1.7] text-muted-foreground max-w-[520px]">
                DataPilot turns business questions into <span className="font-semibold text-foreground">secure queries, deterministic analysis,</span> and traceable visualizations. Every number computed — never hallucinated.
              </p>
              <div className="mt-7 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
                <Link href="/register" className="w-full sm:w-auto"><Button size="lg" variant="accent" className="w-full sm:w-auto h-[48px] px-7 text-[15px]">Start analyzing <ArrowRight className="ml-2 h-4 w-4" /></Button></Link>
                <Link href="/login" className="w-full sm:w-auto"><Button variant="outline" size="lg" className="w-full sm:w-auto h-[48px] glass">View demo <Play className="ml-2 h-3.5 w-3.5 fill-current" /></Button></Link>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1.5 glass px-2.5 py-1 rounded-full"><span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> Demo live</span>
                <span className="font-mono text-[11px] glass px-2 py-1 rounded-full">demo@datapilot.ai / demo1234</span>
                <span className="hidden sm:inline">• No card</span>
              </div>
              {/* Social proof — premium */}
              <div className="mt-10 flex items-center gap-4 p-3 rounded-2xl glass max-w-[420px]">
                <div className="flex -space-x-2">
                  {[1,2,3].map(i=> <img key={i} src={`https://i.pravatar.cc/100?img=${i+13}`} alt="" className="h-8 w-8 rounded-full border-2 border-card object-cover shadow-sm" />)}
                  <div className="h-8 w-8 rounded-full border-2 border-card bg-gradient-to-br from-primary to-violet text-white flex items-center justify-center text-[10px] font-bold shadow-sm">+2k</div>
                </div>
                <div className="text-xs flex-1">
                  <div className="flex items-center gap-1 text-amber-500"><Star className="h-3 w-3 fill-amber-500" /><Star className="h-3 w-3 fill-amber-500" /><Star className="h-3 w-3 fill-amber-500" /><Star className="h-3 w-3 fill-amber-500" /><Star className="h-3 w-3 fill-amber-500" /><span className="ml-1 font-bold text-foreground">4.9/5</span></div>
                  <div className="text-muted-foreground font-medium">Data teams trust evidence, not guesses</div>
                </div>
                <TrendingUp className="h-4 w-4 text-emerald-500 hidden sm:block" />
              </div>
            </div>

            {/* Right bento — 3D perspective */}
            <div className="lg:col-span-7 perspective">
              <div className="relative rounded-[24px] glass-strong shadow-premium-xl overflow-hidden preserve-3d hover-lift" style={{ transform: "rotateY(-2deg) rotateX(2deg)" }}>
                {/* Window chrome — premium */}
                <div className="flex items-center gap-3 px-5 py-3.5 border-b border-border/40 bg-card/50 backdrop-blur">
                  <div className="flex gap-1.5"><div className="h-3 w-3 rounded-full bg-red-400 shadow-sm" /><div className="h-3 w-3 rounded-full bg-yellow-400 shadow-sm" /><div className="h-3 w-3 rounded-full bg-green-400 shadow-sm" /></div>
                  <div className="ml-2 flex items-center gap-2 text-xs">
                    <span className="hidden sm:inline-flex items-center gap-2 rounded-full glass px-3 py-1.5 font-mono text-muted-foreground"><Compass className="h-3.5 w-3.5 text-primary" /> Why did revenue drop in July?</span>
                    <span className="inline-flex sm:hidden text-muted-foreground">July investigation</span>
                  </div>
                  <Badge variant="success" className="ml-auto gap-1.5 text-[10px] shadow-sm"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> Evidence-backed</Badge>
                </div>
                <div className="grid md:grid-cols-5 gap-0">
                  {/* Left pane — glass */}
                  <div className="md:col-span-2 border-r border-border/30 bg-muted/20 p-4 space-y-3.5 hidden md:block">
                    <div className="flex items-center justify-between">
                      <div className="text-[11px] font-bold tracking-widest text-muted-foreground uppercase">Datasets</div>
                      <span className="text-[10px] font-mono glass px-2 py-1 rounded-full font-medium">2 • pgvector</span>
                    </div>
                    <div className="rounded-2xl glass shadow-premium p-3.5 border border-primary/10 hover:border-primary/20 transition-colors group">
                      <div className="flex items-center justify-between"><div className="font-semibold text-sm flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><Database className="h-3.5 w-3.5" /></div> Orders</div><span className="text-[10px] rounded-full bg-emerald-500 text-white px-2 py-0.5 font-bold shadow-sm">LIVE</span></div>
                      <div className="mt-1.5 text-xs text-muted-foreground">2,000 rows • 8 cols • Quality 96.2</div>
                      <div className="mt-3 h-1.5 rounded-full bg-muted overflow-hidden"><div className="h-full w-[96%] bg-gradient-to-r from-primary to-violet rounded-full" /></div>
                    </div>
                    <div className="rounded-2xl glass-subtle p-3.5 opacity-60 hover:opacity-80 transition-opacity">
                      <div className="font-medium text-sm flex items-center gap-2"><div className="h-7 w-7 rounded-lg bg-muted grid place-items-center"><Layers className="h-3.5 w-3.5 text-muted-foreground" /></div> Customers</div>
                      <div className="text-xs text-muted-foreground mt-1">200 rows • 6 cols</div>
                    </div>
                    <div className="pt-1">
                      <div className="text-[11px] font-bold tracking-widest text-muted-foreground uppercase flex items-center gap-1.5"><Cpu className="h-3 w-3" /> Trace</div>
                      <div className="mt-3 space-y-2">
                        {["Understanding question","Checking business definitions","Inspecting dataset","Validating query","Running analysis","Building visualization"].map((s,i)=>(
                          <div key={s} className="flex items-center gap-2.5 text-[11px] text-muted-foreground group" style={{ animationDelay: `${i*50}ms` }}>
                            <span className="h-5 w-5 rounded-full bg-emerald-500/10 border border-emerald-500/20 grid place-items-center shrink-0"><Check className="h-3 w-3 text-emerald-600" /></span>
                            <span className="font-medium">{s}</span>
                            <ChevronRight className="h-3 w-3 ml-auto opacity-0 group-hover:opacity-100 transition-opacity" />
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-xl bg-gradient-to-br from-amber-500/10 to-orange-500/10 border border-amber-500/20 p-3 flex gap-3 backdrop-blur">
                      <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center shrink-0 shadow-sm"><Radio className="h-4 w-4" /></div>
                      <div className="text-[11px] leading-relaxed"><span className="font-bold text-amber-700 dark:text-amber-300">Why? mode</span> — contribution analysis, not LLM guess.</div>
                    </div>
                  </div>
                  {/* Right pane */}
                  <div className="md:col-span-3 p-5 sm:p-6 space-y-4 bg-card/30">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-blue-500/10 to-violet-500/10 border border-blue-500/20 px-3 py-1.5 text-xs font-medium text-blue-700 dark:text-blue-300"><Eye className="h-3.5 w-3.5" /> Efficiency • Jun → Jul</span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-gradient-to-r from-primary to-violet text-white px-3 py-1 text-xs font-bold shadow-glow">12.4% ↓</span>
                      <span className="text-xs text-muted-foreground glass px-2 py-1 rounded-full">Evidence • 32ms</span>
                    </div>
                    <div className="rounded-2xl glass p-4 shadow-premium">
                      <div className="text-[13px] leading-relaxed">
                        Revenue decreased <span className="font-bold text-foreground bg-gradient-to-r from-primary to-violet bg-clip-text text-transparent">12.4%</span> Jun → Jul. Strongest observed: <span className="inline-flex items-center rounded-lg glass px-2 py-1 font-semibold text-xs gap-1"><Globe className="h-3 w-3" /> Enterprise −6.8%</span> <span className="inline-flex items-center rounded-lg glass px-2 py-1 font-semibold text-xs">Europe −4.1%</span> <span className="inline-flex items-center rounded-lg glass px-2 py-1 font-semibold text-xs">Product X −2.9%</span>
                      </div>
                      <div className="mt-3 text-xs text-muted-foreground italic border-l-2 border-amber-500/40 pl-3 bg-amber-500/5 rounded-r-lg py-2">This is an association, not proof of causation.</div>
                    </div>
                    {/* Mini chart — premium */}
                    <div className="rounded-2xl glass p-4 shadow-premium">
                      <div className="flex items-center justify-between mb-3"><span className="text-xs font-bold tracking-wide">Monthly revenue</span><Badge variant="glass" className="font-mono text-[10px]">6 mo • line</Badge></div>
                      <div className="flex items-end gap-2 h-[104px] px-2">
                        {[42,58,56,72,68,44].map((h,i)=>(
                          <div key={i} className="flex-1 flex flex-col items-center gap-2 group">
                            <div className={`w-full rounded-xl transition-all duration-500 ease-out group-hover:scale-105 shadow-sm ${i===5 ? 'bg-gradient-to-t from-amber-500 to-orange-400 shadow-glow-amber' : 'bg-gradient-to-t from-primary to-violet'}`} style={{height: h+12, animationDelay: `${i*80}ms`}} />
                            <span className="text-[10px] font-mono font-medium text-muted-foreground">M{i+1}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-xl bg-[#0A0F1E] text-emerald-300 p-3.5 font-mono text-[11px] overflow-x-auto border border-white/5 shadow-inner">
                      <span className="text-white/40">-- read-only • validated • pgvector</span><br/>
                      <span className="text-violet-300">SELECT</span> region, <span className="text-cyan-300">SUM(amount)</span> <span className="text-violet-300">FROM</span> orders_demo <span className="text-violet-300">GROUP BY</span> region <span className="text-white/40">— 32ms • LIMIT 1000</span>
                    </div>
                  </div>
                </div>
              </div>
              {/* Floating trust — glass */}
              <div className="mt-4 flex items-center justify-center gap-3 text-xs text-muted-foreground glass px-4 py-2 rounded-full mx-auto max-w-[480px] shadow-premium">
                <Shield className="h-3.5 w-3.5 text-emerald-500" /> SOC2-ready • PII masked • Audit logs • <span className="font-semibold text-foreground">Tenant-isolated</span>
              </div>
            </div>
          </div>

          {/* Logo strip — premium */}
          <div className="mt-14 flex flex-wrap items-center justify-center gap-8 sm:gap-12 opacity-50 grayscale hover:grayscale-0 transition-all duration-500">
            {["Acme Co","Northstar","Bloom","Atlas Labs","Quanta"].map(name=>(
              <div key={name} className="text-sm font-semibold tracking-tight text-muted-foreground flex items-center gap-2 hover:text-foreground transition-colors"><span className="h-7 w-7 rounded-xl glass grid place-items-center text-[10px] font-bold shadow-sm">{name[0]}</span> {name}</div>
            ))}
          </div>
        </div>
      </section>

      {/* Demo Video — premium */}
      <section id="demo" className="relative overflow-hidden border-y border-border/40 bg-muted/20">
        <div className="absolute inset-0 bg-grid-premium opacity-20" />
        <div className="orb orb-indigo h-[500px] w-[500px] -top-20 right-0 opacity-10" />
        <div className="orb orb-cyan h-[400px] w-[400px] bottom-0 left-0 opacity-10" />
        <div className="relative mx-auto max-w-[1280px] px-6 py-12 sm:py-16">
          <div className="max-w-3xl mx-auto text-center">
            <div className="inline-flex items-center gap-2 rounded-full glass px-3.5 py-1.5 text-xs font-bold tracking-widest uppercase shadow-premium">
              <Play className="h-3 w-3 text-primary fill-primary" /> Full site tour • 24s • All 6 pages • No signup
            </div>
            <h2 className="mt-4 text-[28px] sm:text-[32px] font-bold tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>
              Tour <span className="text-gradient-indigo">every page</span> in 24 seconds
            </h2>
            <p className="mt-3 text-sm text-muted-foreground leading-relaxed max-w-[640px] mx-auto">
              Landing → <span className="font-semibold text-foreground">Chat</span> → Catalog → Dashboard → Login → Register — one video, full flow. See secure SQL, Why? investigation, and evidence-backed charts.
            </p>
          </div>

          <div className="mt-10 max-w-[960px] mx-auto">
            <DemoVideo />
          </div>

          <div className="mt-8 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 max-w-[960px] mx-auto">
            {[
              { icon: Compass, title: "Landing", desc: "Hero + bento", grad: "from-primary to-violet" },
              { icon: Search, title: "Chat", desc: "AI Pilot", grad: "from-violet to-cyan" },
              { icon: Database, title: "Catalog", desc: "Schema & PII", grad: "from-cyan to-emerald-500" },
              { icon: BarChart3, title: "Dashboard", desc: "KPIs", grad: "from-emerald-500 to-teal-600" },
              { icon: Lock, title: "Login", desc: "JWT • RBAC", grad: "from-amber-500 to-orange-500" },
              { icon: Sparkles, title: "Register", desc: "Workspace", grad: "from-primary to-violet" },
            ].map(f=> (
              <div key={f.title} className="rounded-2xl glass p-3 flex flex-col items-center text-center gap-2 hover-lift">
                <div className={`h-9 w-9 rounded-xl bg-gradient-to-br ${f.grad} text-white grid place-items-center shadow-glow`}><f.icon className="h-4 w-4" /></div>
                <div>
                  <div className="text-xs font-bold">{f.title}</div>
                  <div className="text-[11px] text-muted-foreground leading-tight">{f.desc}</div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
            <Link href="/register"><Button size="lg" className="shadow-glow">Try live demo <ArrowRight className="ml-2 h-4 w-4" /></Button></Link>
            <Link href="/chat"><Button variant="outline" size="lg" className="glass">Open app → chat <Sparkles className="ml-2 h-3.5 w-3.5" /></Button></Link>
            <span className="text-xs text-muted-foreground glass px-3 py-1.5 rounded-full hidden sm:inline-flex">demo@datapilot.ai / demo1234 • 2,000 rows</span>
          </div>
        </div>
      </section>

      {/* How it works — premium stepper */}
      <section id="features" className="mx-auto max-w-[1280px] px-6 py-12 sm:py-16">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full glass px-3 py-1.5 text-xs font-bold tracking-widest uppercase shadow-premium"><div className="h-2 w-2 rounded-full bg-primary animate-pulse" /> How it works</div>
            <h2 className="mt-4 text-[30px] font-bold tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>From question to evidence <span className="text-gradient-indigo">in seconds</span></h2>
            <p className="mt-3 text-sm text-muted-foreground max-w-[560px] leading-relaxed">Deterministic computation. No hallucinations. Every claim traceable to a validated query.</p>
          </div>
          <div className="hidden lg:flex items-center gap-3 text-xs glass px-3 py-2 rounded-full"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Deterministic <span className="text-border">•</span> <span className="h-2 w-2 rounded-full bg-emerald-500" /> Tenant-isolated <span className="text-border">•</span> <span className="h-2 w-2 rounded-full bg-emerald-500" /> Read-only</div>
        </div>
        <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            { icon: Database, n:"01", title: "Connect", desc: "CSV/XLSX/JSON or Postgres. Ingestion validates encoding, types, PII with 96+ quality scoring.", accent:"from-primary to-violet" },
            { icon: Search, n:"02", title: "Ask", desc: "Natural language. Agent inspects schema, memories, metrics and builds secure SQL.", accent:"from-violet to-cyan" },
            { icon: Shield, n:"03", title: "Secure", desc: "Parser → AST → allowlist → LIMIT/timeout → read-only tx. Viewers blocked.", accent:"from-emerald-500 to-teal-500" },
            { icon: BarChart3, n:"04", title: "Evidence", desc: "Charts, SQL, row counts, citations. Every number traceable to execution.", accent:"from-amber-500 to-orange-500" },
          ].map(f=>(
            <Card key={f.title} className="group relative overflow-hidden hover-lift">
              <div className={`absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r ${f.accent} opacity-60 group-hover:opacity-100 transition-opacity`} />
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between"><div className={`h-10 w-10 rounded-xl bg-gradient-to-br ${f.accent} text-white grid place-items-center shadow-glow group-hover:scale-105 transition-transform duration-300`}><f.icon className="h-5 w-5" /></div><span className="text-xs font-mono font-bold text-muted-foreground/50 group-hover:text-muted-foreground transition-colors">{f.n}</span></div>
                <CardTitle className="text-[15px] mt-4 group-hover:text-primary transition-colors">{f.title}</CardTitle>
              </CardHeader>
              <CardContent><CardDescription className="text-[13px] leading-relaxed">{f.desc}</CardDescription></CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* Bento features — premium */}
      <section id="investigation" className="border-y border-border/40 bg-muted/20 relative overflow-hidden">
        <div className="absolute inset-0 bg-grid-premium opacity-30" />
        <div className="orb orb-indigo h-[400px] w-[400px] -top-20 right-0 opacity-20" />
        <div className="relative mx-auto max-w-[1280px] px-6 py-12 sm:py-16">
          <div className="flex items-center gap-2 text-xs font-bold tracking-widest text-muted-foreground uppercase"><Layers className="h-4 w-4" /> Product capabilities</div>
          <div className="mt-6 grid lg:grid-cols-12 gap-5">
            <Card className="lg:col-span-7 relative overflow-hidden hover-lift group">
              <div className="absolute -top-20 -right-20 h-64 w-64 rounded-full bg-gradient-to-br from-amber-500/10 to-orange-500/10 blur-2xl group-hover:from-amber-500/15 transition-all" />
              <CardHeader>
                <div className="flex items-center gap-3"><div className="h-10 w-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center shadow-glow-amber"><Brain className="h-5 w-5" /></div><CardTitle className="text-[16px]">Why? Investigation Mode</CardTitle><Badge variant="warning" className="ml-auto shadow-sm">Signature</Badge></div>
                <CardDescription className="text-[13px] leading-relaxed">Recursive contribution: Revenue ↓12.4% → Enterprise ↓17% (contrib −6.8%) → Europe ↓23% → causality disclaimer with evidence.</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="rounded-xl glass p-4 font-mono text-xs shadow-inner">
                  <div className="flex items-center gap-2"><div className="h-2 w-2 rounded-full bg-red-500 animate-pulse" /> Revenue <span className="text-red-600 font-bold">↓ 12.4%</span></div>
                  <div className="pl-4 border-l-2 border-amber-500/20 ml-1 mt-2 space-y-2 text-muted-foreground">
                    <div className="flex items-center gap-2">Enterprise <span className="text-red-600 font-bold">↓17.2%</span> <span className="text-muted-foreground/60">contrib −6.8%</span><div className="ml-auto h-1 w-12 rounded-full bg-red-500/20"><div className="h-full w-[68%] bg-red-500 rounded-full" /></div></div>
                    <div className="flex items-center gap-2">Europe <span className="text-red-600 font-bold">↓23.1%</span> <span className="text-muted-foreground/60">contrib −4.1%</span><div className="ml-auto h-1 w-8 rounded-full bg-amber-500/20"><div className="h-full w-[41%] bg-amber-500 rounded-full" /></div></div>
                    <div className="flex items-center gap-2">Product X <span className="text-red-600 font-bold">↓31.7%</span> <span className="text-muted-foreground/60">contrib −2.9%</span></div>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card className="lg:col-span-5 hover-lift">
              <CardHeader><div className="h-10 w-10 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow"><BarChart3 className="h-5 w-5" /></div><CardTitle className="text-[16px] mt-3">Visualization Engine</CardTitle><CardDescription>Auto line/bar/scatter/KPI. Structured spec + Recharts, export, resize.</CardDescription></CardHeader>
              <CardContent>
                <div className="grid grid-cols-3 gap-3 text-center">
                  {[
                    {k:"Line", v:"Time", c:"from-primary to-violet"},
                    {k:"Bar", v:"Rank", c:"from-violet to-cyan"},
                    {k:"Scatter", v:"Corr", c:"from-cyan to-emerald-500"},
                  ].map(c=> <div key={c.k} className="rounded-xl glass p-3 hover-lift group"><div className={`h-8 w-8 mx-auto rounded-lg bg-gradient-to-br ${c.c} mb-2 grid place-items-center text-white shadow-sm group-hover:scale-105 transition-transform`}><BarChart3 className="h-4 w-4" /></div><div className="text-xs font-bold">{c.k}</div><div className="text-[11px] text-muted-foreground">{c.v}</div></div>)}
                </div>
              </CardContent>
            </Card>
            {[
              { icon: Activity, title: "Anomaly Detection", desc: "Z-score, IQR, Isolation Forest. Not LLM guessing — deterministic statistics.", grad:"from-emerald-500 to-teal-600" },
              { icon: Zap, title: "Forecasting", desc: "Linear trend + seasonality, 95% interval, observed vs projected with disclaimer.", grad:"from-amber-500 to-orange-600" },
              { icon: Lock, title: "RBAC & Tenant Isolation", desc: "Owner/Admin/Analyst/Viewer • blocked/masked PII • 403 on cross-tenant.", grad:"from-primary to-violet" },
              { icon: FileText, title: "Executive Reports", desc: "One-click monthly: KPIs, trends, drivers, risks. Chart + SQL included.", grad:"from-violet to-cyan" },
            ].map(f=>(
              <Card key={f.title} className="lg:col-span-3 hover-lift group">
                <CardHeader className="flex-row items-start gap-3 space-y-0 p-5">
                  <div className={`h-10 w-10 rounded-xl bg-gradient-to-br ${f.grad} text-white grid place-items-center shrink-0 shadow-glow group-hover:scale-105 transition-transform duration-300`}><f.icon className="h-4 w-4" /></div>
                  <div><CardTitle className="text-[13px] leading-none">{f.title}</CardTitle><CardDescription className="mt-2 text-[12.5px] leading-relaxed">{f.desc}</CardDescription></div>
                </CardHeader>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Security — premium */}
      <section id="security" className="mx-auto max-w-[1280px] px-6 py-12 sm:py-16">
        <div className="grid lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-5">
            <Badge variant="outline" className="mb-4 gap-2 glass shadow-sm"><Shield className="h-3.5 w-3.5 text-amber-500" /> Security First</Badge>
            <h2 className="text-[28px] font-bold tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>Never trust <span className="text-gradient-indigo">LLM-generated SQL</span></h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground">Every query passes a deterministic pipeline — parser, AST, forbidden-ops, allowlist, complexity, LIMIT, timeout, read-only. Viewers cannot execute arbitrary SQL. Dataset content is untrusted data, never an instruction.</p>
            <ul className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
              {["SQLGlot AST validation","Forbidden: INSERT/DROP/COPY","Table/column auth + PII block","Prompt injection defense","Audit logs & rate limiting","Tenant-isolated pgvector"].map(x=>(
                <li key={x} className="flex gap-2.5 items-start text-[13px] glass px-3 py-2 rounded-xl"><Check className="h-4 w-4 text-emerald-500 mt-0.5 shrink-0" /> {x}</li>
              ))}
            </ul>
            <div className="mt-7 flex gap-3">
              <Link href="/register"><Button>Start secure analysis</Button></Link>
              <a href="#" className="inline-flex items-center gap-1 text-sm font-medium px-3 py-2 hover:bg-muted rounded-xl transition-colors">Read threat model <ChevronRight className="h-4 w-4" /></a>
            </div>
          </div>
          <Card className="lg:col-span-7 overflow-hidden p-0 shadow-premium-xl">
            <div className="bg-gradient-to-r from-[#0A0F1E] to-[#131A3A] text-white px-5 py-3.5 flex items-center gap-3 text-xs font-medium"><Shield className="h-4 w-4 text-amber-400" /> SQL Security Pipeline — 11 gates <Badge variant="success" className="ml-auto text-[10px]">All enforced</Badge></div>
            <div className="p-4 space-y-1.5 bg-muted/20">
              {["LLM SQL","SQL parser","AST validation","Forbidden op detection","Schema validation","Table/column auth","Complexity check","LIMIT enforcement","Timeout (30s)","Read-only transaction","Execution"].map((s,i)=>(
                <div key={s} className="flex items-center gap-3 group"><span className="text-[11px] font-mono text-muted-foreground/50 w-6 text-right font-bold">{String(i+1).padStart(2,'0')}</span><span className="flex-1 glass px-4 py-2.5 rounded-xl text-[13px] font-medium flex items-center justify-between group-hover:border-primary/20 group-hover:shadow-premium transition-all">{s}<span className="h-6 w-6 rounded-full bg-emerald-500/10 border border-emerald-500/20 grid place-items-center"><Check className="h-3 w-3 text-emerald-600" /></span></span></div>
              ))}
            </div>
            <div className="px-4 py-3 bg-gradient-to-r from-amber-500/10 to-orange-500/10 border-t border-amber-500/20 text-xs text-amber-800 dark:text-amber-200 flex gap-2.5"><Lock className="h-4 w-4 mt-0.5 shrink-0" /> PII columns blocked at generation + masked at execution. Cross-tenant queries return 403 — verified by integration tests.</div>
          </Card>
        </div>
      </section>

      {/* FAQ — premium */}
      <section className="border-t border-border/40 bg-muted/20">
        <div className="mx-auto max-w-[980px] px-6 py-12">
          <h2 className="text-2xl font-bold text-center" style={{ fontFamily: "var(--font-heading)" }}>FAQ</h2>
          <div className="mt-8 grid md:grid-cols-3 gap-5 text-sm">
            <Card className="p-5 hover-lift"><div className="h-8 w-8 rounded-lg bg-gradient-to-br from-primary to-violet text-white grid place-items-center mb-3"><Brain className="h-4 w-4" /></div><div className="font-semibold">Does it fabricate numbers?</div><div className="text-muted-foreground mt-2 text-[13px] leading-relaxed">Never. Every number is computed via SQL + Python. LLM is orchestrator, not calculator. Evidence trace included.</div></Card>
            <Card className="p-5 hover-lift"><div className="h-8 w-8 rounded-lg bg-gradient-to-br from-violet to-cyan text-white grid place-items-center mb-3"><Database className="h-4 w-4" /></div><div className="font-semibold">What data sources?</div><div className="text-muted-foreground mt-2 text-[13px]">CSV, XLSX, JSON today. Native Postgres + pgvector. MySQL/BigQuery/Snowflake/Mongo/REST on roadmap via connectors.</div></Card>
            <Card className="p-5 hover-lift"><div className="h-8 w-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center mb-3"><Cpu className="h-4 w-4" /></div><div className="font-semibold">Can I switch LLM?</div><div className="text-muted-foreground mt-2 text-[13px]">Yes. OpenAI, Anthropic via xKiro, Gemini, Mistral, DeepSeek, Qwen, Ollama — same business logic, swappable via env.</div></Card>
          </div>
        </div>
      </section>

      <footer className="border-t border-border/40 glass">
        <div className="mx-auto max-w-[1280px] px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3 text-sm">
            <DataPilotLogo size={26} />
            <span className="font-semibold">DataPilot AI</span>
            <span className="hidden sm:inline text-muted-foreground">© 2026 Evidence-backed BI.</span>
          </div>
          <div className="flex items-center gap-6 text-sm text-muted-foreground">
            <span className="hidden md:inline-flex items-center gap-2 glass px-3 py-1 rounded-full text-xs"><span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> All systems operational</span>
            <a href="#" className="hover:text-foreground transition-colors">Privacy</a><a href="#" className="hover:text-foreground transition-colors">Security</a><a href="https://github.com" className="hover:text-foreground transition-colors">GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  )
}
