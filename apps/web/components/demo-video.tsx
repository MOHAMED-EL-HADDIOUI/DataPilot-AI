"use client"
import { useRef, useState, useEffect } from "react"
import { Play, Pause, Volume2, VolumeX, Maximize, Sparkles, Check, Compass } from "lucide-react"
import { Badge } from "@/components/ui/badge"

export function DemoVideo({ src = "/demo.mp4", poster = "/demo-poster.jpg", className = "" }: { src?: string; poster?: string; className?: string }) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const [playing, setPlaying] = useState(false)
  const [muted, setMuted] = useState(true)
  const [progress, setProgress] = useState(0)
  const [showControls, setShowControls] = useState(true)

  useEffect(() => {
    const v = videoRef.current
    if (!v) return
    const onTime = () => setProgress((v.currentTime / (v.duration || 1)) * 100)
    const onPlay = () => setPlaying(true)
    const onPause = () => setPlaying(false)
    v.addEventListener("timeupdate", onTime)
    v.addEventListener("play", onPlay)
    v.addEventListener("pause", onPause)
    return () => {
      v.removeEventListener("timeupdate", onTime)
      v.removeEventListener("play", onPlay)
      v.removeEventListener("pause", onPause)
    }
  }, [])

  function togglePlay() {
    const v = videoRef.current
    if (!v) return
    if (v.paused) v.play()
    else v.pause()
  }

  function toggleMute() {
    const v = videoRef.current
    if (!v) return
    v.muted = !v.muted
    setMuted(v.muted)
  }

  function seek(e: React.MouseEvent<HTMLDivElement>) {
    const v = videoRef.current
    const bar = e.currentTarget
    if (!v || !v.duration) return
    const rect = bar.getBoundingClientRect()
    const pct = (e.clientX - rect.left) / rect.width
    v.currentTime = pct * v.duration
  }

  function fullscreen() {
    const el = containerRef.current
    if (!el) return
    if (document.fullscreenElement) document.exitFullscreen()
    else el.requestFullscreen()
  }

  return (
    <div ref={containerRef} className={`group relative perspective ${className}`}>
      {/* Orbs behind */}
      <div className="absolute -top-12 -right-12 h-64 w-64 rounded-full bg-gradient-to-br from-primary/20 to-violet/20 blur-3xl pointer-events-none -z-10" />
      <div className="absolute -bottom-12 -left-12 h-64 w-64 rounded-full bg-gradient-to-br from-cyan/20 to-emerald-500/10 blur-3xl pointer-events-none -z-10" />

      {/* Video container — premium glass with 3D */}
      <div
        className="relative rounded-[24px] overflow-hidden glass-strong shadow-premium-xl border border-border/50 preserve-3d hover-lift"
        onMouseMove={(e) => {
          if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return
          const el = e.currentTarget as HTMLDivElement
          const rect = el.getBoundingClientRect()
          const x = (e.clientX - rect.left) / rect.width - 0.5
          const y = (e.clientY - rect.top) / rect.height - 0.5
          el.style.transform = `perspective(1000px) rotateY(${x * 3}deg) rotateX(${-y * 3}deg)`
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLDivElement).style.transform = "perspective(1000px) rotateY(0) rotateX(0)"
        }}
        style={{ transition: "transform 600ms var(--ease-out)" }}
        onMouseEnter={() => setShowControls(true)}
      >
        {/* Top bar — mac chrome + live */}
        <div className="absolute top-0 inset-x-0 z-20 flex items-center justify-between px-4 py-3 bg-gradient-to-b from-black/50 to-transparent pointer-events-none">
          <div className="flex items-center gap-2">
            <div className="flex gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-red-400 shadow-sm" />
              <span className="h-2.5 w-2.5 rounded-full bg-yellow-400 shadow-sm" />
              <span className="h-2.5 w-2.5 rounded-full bg-green-400 shadow-sm" />
            </div>
            <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-white/10 backdrop-blur border border-white/15 px-2.5 py-1 text-[11px] font-medium text-white ml-3">
              <Compass className="h-3 w-3" /> Full tour • 24s • 6 pages
            </span>
          </div>
          <Badge variant="success" className="pointer-events-auto text-[10px] gap-1 shadow-glow">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> All pages
          </Badge>
        </div>

        <video
          ref={videoRef}
          src={src}
          poster={poster}
          muted={muted}
          loop
          autoPlay
          playsInline
          preload="metadata"
          className="w-full aspect-video object-cover bg-[#070B1F] cursor-pointer"
          onClick={togglePlay}
          onMouseEnter={() => setShowControls(true)}
        />

        {/* Center play — glass */}
        {!playing && (
          <button
            onClick={togglePlay}
            className="absolute inset-0 grid place-items-center bg-black/20 backdrop-blur-[2px] group-hover:bg-black/30 transition-colors"
            aria-label="Play demo"
          >
            <div className="h-20 w-20 rounded-full bg-white text-[#070B1F] grid place-items-center shadow-premium-xl hover:scale-105 active:scale-95 transition-transform duration-200 ease-out">
              <Play className="h-8 w-8 fill-current ml-1" />
            </div>
            <div className="absolute bottom-6 left-1/2 -translate-x-1/2 glass px-4 py-2 rounded-full text-xs font-medium flex items-center gap-2 shadow-premium">
              <Sparkles className="h-3.5 w-3.5 text-primary" /> Click to play • demo@datapilot.ai / demo1234
            </div>
          </button>
        )}

        {/* Bottom controls — glass */}
        <div
          className={`absolute bottom-0 inset-x-0 p-3 bg-gradient-to-t from-black/60 via-black/20 to-transparent transition-opacity duration-300 ${showControls || !playing ? "opacity-100" : "opacity-0 group-hover:opacity-100"}`}
        >
          <div className="glass rounded-xl p-2.5 flex items-center gap-3 shadow-premium">
            <button onClick={togglePlay} className="h-8 w-8 rounded-lg bg-primary text-white grid place-items-center hover:bg-primary/90 active:scale-95 transition-all shrink-0">
              {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5 fill-current ml-0.5" />}
            </button>
            <div className="flex-1 h-1.5 rounded-full bg-muted overflow-hidden cursor-pointer group/progress" onClick={seek}>
              <div className="h-full bg-gradient-to-r from-primary to-violet rounded-full transition-all duration-150" style={{ width: `${progress}%` }} />
            </div>
            <div className="hidden sm:flex items-center gap-1.5 text-[11px] font-mono text-muted-foreground glass px-2 py-1 rounded-full">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> LIVE
            </div>
            <button onClick={toggleMute} className="h-8 w-8 rounded-lg glass grid place-items-center hover:bg-card transition-colors">
              {muted ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
            </button>
            <button onClick={fullscreen} className="h-8 w-8 rounded-lg glass grid place-items-center hover:bg-card transition-colors">
              <Maximize className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Caption — presents all pages */}
      <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs">
        <span className="inline-flex items-center gap-1.5 glass px-3 py-1.5 rounded-full"><Check className="h-3 w-3 text-emerald-500" /> All 6 pages: Landing • Chat • Catalog • Dashboard • Login • Register</span>
        <span className="inline-flex items-center gap-1.5 glass px-3 py-1.5 rounded-full"><Sparkles className="h-3 w-3 text-primary" /> Replace: drop <code className="bg-muted px-1.5 py-0.5 rounded border font-mono">public/demo.mp4</code> • 1280×720</span>
      </div>
    </div>
  )
}
