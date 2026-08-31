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
import { Building2, Shield, Sparkles, ArrowRight, Check, Layers, Cpu, TrendingUp } from "lucide-react"

export default function RegisterPage() {
  const [fullName, setFullName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [org, setOrg] = useState("")
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState("")
  const router = useRouter()
  const setAuth = useAuthStore(s=>s.setAuth)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true); setErr("")
    try {
      const res = await fetch(`${API_URL}/api/auth/register`, { method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify({ email, password, full_name: fullName, organization_name: org || undefined }) })
      if(!res.ok) throw new Error((await res.json()).detail || "Registration failed")
      const data = await res.json()
      const meRes = await fetch(`${API_URL}/api/auth/me`, { headers:{ Authorization:`Bearer ${data.access_token}` } })
      const me = await meRes.json()
      setAuth(data.access_token, data.refresh_token, me)
      router.push("/chat")
    } catch(e:any){ setErr(e.message) } finally{ setLoading(false) }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-background overflow-hidden">
      <div className="flex flex-col min-h-screen order-2 lg:order-1 relative">
        <div className="absolute inset-0 bg-grid-premium opacity-30 pointer-events-none hidden lg:block" />
        <div className="flex h-[64px] items-center justify-between px-6 border-b border-border/40 glass sticky top-0 z-10">
          <Link href="/"><DataPilotLogo size={28} withWordmark /></Link>
          <div className="flex items-center gap-3"><ThemeToggle /><Link href="/login" className="hidden sm:inline-flex text-sm font-medium px-4 py-2 rounded-xl hover:bg-muted transition-colors">Sign in</Link></div>
        </div>
        <div className="flex-1 flex items-center justify-center p-6 sm:p-10 relative">
          <div className="absolute top-10 left-10 h-32 w-32 rounded-full bg-gradient-to-br from-primary/10 to-violet/10 blur-2xl pointer-events-none animate-float" />
          <Card className="w-full max-w-[460px] shadow-premium-xl border-border/50 animate-scale-in">
            <CardHeader className="pb-4">
              <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-primary to-violet text-white grid place-items-center shadow-glow mb-1"><Sparkles className="h-5 w-5" /></div>
              <CardTitle className="text-[22px]" style={{ fontFamily: "var(--font-heading)" }}>Create workspace</CardTitle>
              <CardDescription>Start analyzing in seconds • Free • No card required</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={submit} className="space-y-4">
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="sm:col-span-2"><label className="text-sm font-medium">Full name</label><Input value={fullName} onChange={e=>setFullName(e.target.value)} required className="mt-1.5" placeholder="Alex Morgan" /></div>
                  <div className="sm:col-span-2"><label className="text-sm font-medium">Work email</label><Input value={email} onChange={e=>setEmail(e.target.value)} type="email" required className="mt-1.5" placeholder="alex@company.com" /></div>
                  <div className="sm:col-span-2"><label className="text-sm font-medium">Password <span className="text-xs font-normal text-muted-foreground">• min 8 chars, secure</span></label><Input value={password} onChange={e=>setPassword(e.target.value)} type="password" required minLength={8} className="mt-1.5" placeholder="••••••••" /></div>
                  <div className="sm:col-span-2"><label className="text-sm font-medium flex items-center gap-1.5"><Building2 className="h-3.5 w-3.5 text-muted-foreground" /> Organization <span className="text-xs font-normal text-muted-foreground">(optional)</span></label><Input value={org} onChange={e=>setOrg(e.target.value)} className="mt-1.5" placeholder="Acme Inc." /></div>
                </div>
                {err && <div className="text-sm text-red-600 bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900/50 rounded-xl p-3.5 animate-slide-in">{err}</div>}
                <div className="rounded-2xl bg-gradient-to-br from-primary/5 via-violet/5 to-cyan/5 border border-primary/10 p-3.5 flex gap-3">
                  <div className="h-8 w-8 rounded-xl bg-emerald-500 text-white grid place-items-center shrink-0 shadow-sm"><Check className="h-4 w-4" /></div>
                  <div className="text-xs leading-relaxed text-muted-foreground"><span className="font-semibold text-foreground">You’ll get a tenant-isolated workspace</span> with demo data (2,000 rows) and Why? investigation to try instantly. No setup, no credit card.</div>
                </div>
                <Button type="submit" className="w-full h-11 text-[15px] shadow-glow" disabled={loading}>{loading?"Creating…":"Create workspace"} {!loading && <ArrowRight className="ml-2 h-4 w-4" />}</Button>
                <div className="text-center text-sm text-muted-foreground">Already have an account? <Link href="/login" className="font-semibold text-primary hover:underline">Sign in →</Link></div>
                <div className="flex items-center justify-center gap-3 text-[11px] text-muted-foreground pt-3 border-t border-border/40">
                  <span className="flex items-center gap-1"><Shield className="h-3 w-3 text-emerald-500" /> SOC2</span>
                  <span className="h-3 w-px bg-border" />
                  <span>Tenant-isolated</span>
                  <span className="h-3 w-px bg-border" />
                  <span>Free</span>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
      <div className="hidden lg:flex flex-col justify-between relative overflow-hidden bg-gradient-to-br from-[#070B1F] via-[#131A3A] to-[#1E1B4B] text-white p-10 order-1 lg:order-2">
        <div className="absolute inset-0 bg-grid-premium opacity-[0.06]" />
        <div className="orb orb-indigo h-[500px] w-[500px] -bottom-32 -left-32 opacity-50" />
        <div className="orb orb-cyan h-[400px] w-[400px] top-20 right-0 opacity-30" />
        <div className="relative">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/10 backdrop-blur border border-white/15 px-3.5 py-1.5 text-xs font-medium"><Sparkles className="h-3.5 w-3.5 text-amber-300" /> New • pgvector + Why? mode</div>
          <h2 className="mt-8 text-[30px] font-bold leading-tight tracking-tight" style={{ fontFamily: "var(--font-heading)" }}>Evidence, <br/><span className="bg-gradient-to-r from-violet-300 to-cyan-300 bg-clip-text text-transparent">not guesses.</span></h2>
          <p className="mt-3 text-white/70 text-sm leading-relaxed max-w-[420px]">Join data teams who validate every number. From question to chart to SQL — all traceable, all auditable.</p>
          <div className="mt-8 grid grid-cols-3 gap-3 text-center">
            {[
              {k:"99.9%", v:"Uptime", i: Shield},
              {k:"<100ms", v:"Avg query", i: Cpu},
              {k:"SOC2", v:"Ready", i: TrendingUp},
            ].map(s=> <div key={s.k} className="rounded-2xl bg-white/5 backdrop-blur border border-white/10 p-4 hover:bg-white/10 transition-colors"><s.i className="h-5 w-5 mx-auto text-white/50 mb-1" /><div className="font-bold text-white">{s.k}</div><div className="text-xs text-white/60">{s.v}</div></div>)}
          </div>
          <div className="mt-8 rounded-2xl glass bg-white/5 backdrop-blur-xl border border-white/10 p-4">
            <div className="flex items-center gap-3">
              <Layers className="h-5 w-5 text-violet-300" />
              <div className="text-sm font-semibold">What you get Day 1</div>
              <Check className="h-4 w-4 text-emerald-400 ml-auto" />
            </div>
            <ul className="mt-3 space-y-2 text-sm">
              {["Secure SQL pipeline (11 gates)","Tenant-isolated datasets + pgvector","PII masking & audit logs"].map(t=> <li key={t} className="flex gap-2.5 text-white/80"><Check className="h-4 w-4 text-emerald-400 mt-0.5 shrink-0" /> {t}</li>)}
            </ul>
          </div>
        </div>
        <div className="relative rounded-2xl bg-white text-[#070B1F] p-5 shadow-premium-xl">
          <div className="flex items-center gap-2 text-xs font-bold tracking-widest uppercase text-muted-foreground"><Shield className="h-3.5 w-3.5 text-primary" /> Trusted by data teams</div>
          <div className="mt-3 flex -space-x-2">
            {[1,2,3,4].map(i=> <img key={i} src={`https://i.pravatar.cc/100?img=${i+10}`} alt="" className="h-8 w-8 rounded-full border-2 border-white object-cover" />)}
            <div className="h-8 w-8 rounded-full border-2 border-white bg-[#070B1F] text-white grid place-items-center text-[10px] font-bold">+1k</div>
          </div>
          <div className="mt-3 text-sm leading-relaxed text-muted-foreground">“DataPilot finally made our BI trustworthy. Every chart has a SQL receipt.”</div>
        </div>
      </div>
    </div>
  )
}
