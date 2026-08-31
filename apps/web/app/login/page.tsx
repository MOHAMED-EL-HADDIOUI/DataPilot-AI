"use client"
import { useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { API_URL } from "@/lib/utils"
import { useAuthStore } from "@/lib/store"
import { DataPilotLogo } from "@/components/logo"
import { ThemeToggle } from "@/components/theme-toggle"
import { Shield, Sparkles, ArrowRight, Eye, Lock, EyeOff, Check, Compass, TrendingUp, Layers } from "lucide-react"

export default function LoginPage() {
  const [email, setEmail] = useState("demo@datapilot.ai")
  const [password, setPassword] = useState("demo1234")
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState("")
  const [show, setShow] = useState(false)
  const router = useRouter()
  const setAuth = useAuthStore(s=>s.setAuth)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true); setErr("")
    try {
      const res = await fetch(`${API_URL}/api/auth/login`, { method:"POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ email, password }) })
      if(!res.ok) throw new Error((await res.json()).detail || "Login failed")
      const data = await res.json()
      const meRes = await fetch(`${API_URL}/api/auth/me`, { headers: { Authorization: `Bearer ${data.access_token}` } })
      const me = await meRes.json()
      setAuth(data.access_token, data.refresh_token, me)
      router.push("/chat")
    } catch(e:any) { setErr(e.message) }
    finally { setLoading(false) }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-background overflow-hidden">
      {/* Left — premium brand panel with 3D */}
      <div className="hidden lg:flex flex-col justify-between relative overflow-hidden bg-gradient-to-br from-[#070B1F] via-[#131A3A] to-[#1E1B4B] text-white p-10">
        <div className="absolute inset-0 bg-grid-premium opacity-10" />
        <div className="orb orb-indigo h-[500px] w-[500px] -top-32 -right-32 animate-float opacity-60" />
        <div className="orb orb-violet h-[400px] w-[400px] bottom-0 -left-20 animate-float-slow opacity-40" />
        <div className="orb orb-cyan h-[300px] w-[300px] top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 opacity-20 blur-3xl" />

        <div className="relative">
          <Link href="/" className="inline-flex group">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-white text-[#070B1F] grid place-items-center font-bold text-sm shadow-glow">DP</div>
              <span className="font-semibold tracking-tight">DataPilot AI</span>
              <span className="rounded-full bg-white/10 border border-white/15 px-2 py-0.5 text-[10px] font-bold tracking-widest">BETA</span>
            </div>
          </Link>
          <div className="mt-14 max-w-[480px]">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/10 backdrop-blur border border-white/15 px-3.5 py-1.5 text-xs font-medium shadow-premium">
              <Sparkles className="h-3.5 w-3.5 text-amber-300" /> Evidence, not guesses
              <span className="h-1 w-1 rounded-full bg-white/40" />
              <span className="text-white/60">SOC2-ready</span>
            </div>
            <h1 className="mt-6 text-[32px] font-bold leading-[1.05] tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>
              Welcome back.<br/>
              <span className="bg-gradient-to-r from-violet-300 via-cyan-300 to-indigo-300 bg-clip-text text-transparent">Your data is waiting.</span>
            </h1>
            <p className="mt-4 text-white/70 text-[14px] leading-relaxed">Sign in to continue your investigation. Every query is validated, every number traceable to execution.</p>
            <div className="mt-8 grid grid-cols-3 gap-3">
              {[
                { k: "11", l: "Security gates", i: Shield },
                { k: "2k", l: "Demo rows", i: Layers },
                { k: "14", l: "ms avg", i: TrendingUp },
              ].map(s=> (
                <div key={s.k} className="rounded-2xl bg-white/5 backdrop-blur border border-white/10 p-3.5 text-center hover:bg-white/10 transition-colors">
                  <s.i className="h-4 w-4 mx-auto text-white/60 mb-1" />
                  <div className="font-bold text-white">{s.k}</div>
                  <div className="text-[10px] text-white/60 uppercase tracking-widest font-medium">{s.l}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div className="relative space-y-3">
          <div className="rounded-2xl bg-white/5 backdrop-blur-xl border border-white/10 p-4 shadow-premium">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 grid place-items-center shadow-glow"><Compass className="h-4 w-4 text-white" /></div>
              <div>
                <div className="text-sm font-semibold">Why? Investigation</div>
                <div className="text-xs text-white/60">Recursive contribution • not LLM guess</div>
              </div>
              <Check className="h-4 w-4 text-emerald-400 ml-auto" />
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-white/50">
            <Shield className="h-3.5 w-3.5" /> Tenant-isolated • PII masked • Audit logs
          </div>
        </div>
      </div>

      {/* Right — form premium */}
      <div className="flex flex-col min-h-screen relative">
        <div className="absolute inset-0 bg-gradient-to-b from-muted/30 via-transparent to-transparent pointer-events-none lg:hidden" />
        <div className="flex h-[64px] items-center justify-between px-6 border-b border-border/40 glass sticky top-0 z-10 lg:justify-end">
          <Link href="/" className="lg:hidden"><DataPilotLogo size={28} withWordmark /></Link>
          <div className="flex items-center gap-2">
            <span className="hidden sm:inline text-xs text-muted-foreground">New here?</span>
            <Link href="/register" className="text-sm font-medium hover:text-primary transition-colors">Create workspace</Link>
            <ThemeToggle />
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center p-6 sm:p-10 relative">
          <div className="absolute top-20 right-10 h-40 w-40 rounded-full bg-gradient-to-br from-primary/10 to-violet/10 blur-2xl pointer-events-none hidden sm:block animate-float" />
          <Card className="w-full max-w-[440px] shadow-premium-xl border-border/50 animate-scale-in">
            <CardHeader className="pb-4 space-y-3">
              <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow mx-auto lg:mx-0">
                <Compass className="h-6 w-6" />
              </div>
              <div className="text-center lg:text-left">
                <CardTitle className="text-[22px]" style={{ fontFamily: "var(--font-heading)" }}>Welcome back</CardTitle>
                <CardDescription className="mt-1.5">Sign in to DataPilot AI • Demo ready in 1 click</CardDescription>
              </div>
            </CardHeader>
            <CardContent>
              <form onSubmit={submit} className="space-y-4">
                <div className="space-y-1.5">
                  <label className="text-sm font-medium flex items-center gap-1.5">Email <span className="text-xs font-normal text-muted-foreground">• work email</span></label>
                  <Input value={email} onChange={e=>setEmail(e.target.value)} type="email" required placeholder="you@company.com" autoComplete="email" />
                </div>
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between"><label className="text-sm font-medium">Password</label><Link href="#" className="text-xs text-muted-foreground hover:text-foreground transition-colors">Forgot?</Link></div>
                  <div className="relative">
                    <Input value={password} onChange={e=>setPassword(e.target.value)} type={show ? "text" : "password"} required className="pr-11" placeholder="••••••••" autoComplete="current-password" />
                    <button type="button" onClick={()=>setShow(!show)} className="absolute right-1.5 top-1.5 h-8 w-8 grid place-items-center rounded-lg hover:bg-muted transition-colors">
                      {show ? <EyeOff className="h-4 w-4 text-muted-foreground" /> : <Eye className="h-4 w-4 text-muted-foreground" />}
                    </button>
                  </div>
                </div>
                {err && <div className="text-sm text-red-600 bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900/50 rounded-xl p-3.5 flex gap-2.5 animate-slide-in"><Lock className="h-4 w-4 mt-0.5 shrink-0" /> <span>{err}</span></div>}
                <div className="rounded-2xl bg-gradient-to-br from-amber-500/10 via-orange-500/5 to-amber-500/10 border border-amber-500/20 p-3.5 flex gap-3">
                  <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 text-white grid place-items-center shrink-0 shadow-glow-amber"><Sparkles className="h-4 w-4" /></div>
                  <div className="text-xs leading-relaxed">
                    <div className="font-bold text-amber-800 dark:text-amber-200">Demo in one click</div>
                    <div className="text-amber-700/80 dark:text-amber-200/70 mt-0.5 font-mono bg-white/60 dark:bg-black/20 px-2 py-1 rounded-lg border border-amber-500/10 inline-block">demo@datapilot.ai / demo1234</div>
                    <div className="mt-1 text-[11px]">2,000 rows • Why? mode • pgvector</div>
                  </div>
                </div>
                <Button type="submit" className="w-full h-11 text-[15px] shadow-glow" disabled={loading}>
                  {loading ? "Signing in…" : "Sign in"} {!loading && <ArrowRight className="ml-2 h-4 w-4" />}
                </Button>
                <div className="relative flex items-center gap-3 py-2">
                  <div className="h-px flex-1 bg-border" />
                  <span className="text-xs text-muted-foreground bg-card px-2">or</span>
                  <div className="h-px flex-1 bg-border" />
                </div>
                <div className="text-center text-sm text-muted-foreground">No account? <Link href="/register" className="font-semibold text-primary hover:underline">Create workspace →</Link></div>
                <div className="flex items-center justify-center gap-4 text-[11px] text-muted-foreground pt-2 border-t border-border/40">
                  <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> SOC2-ready</span>
                  <span className="h-3 w-px bg-border" />
                  <span>Tenant-isolated</span>
                  <span className="h-3 w-px bg-border" />
                  <span>No card</span>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
        <div className="p-4 text-center text-xs text-muted-foreground border-t border-border/40 lg:border-0">© 2026 DataPilot AI • Evidence-backed BI • <Link href="#" className="hover:text-foreground">Privacy</Link></div>
      </div>
    </div>
  )
}
