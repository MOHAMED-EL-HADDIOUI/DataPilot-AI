"use client"
import { cn } from "@/lib/utils"

export function DataPilotLogo({ size = 32, withWordmark = false, className }: { size?: number; withWordmark?: boolean; className?: string }) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        {/* Outer compass ring — navy */}
        <rect x="2" y="2" width="28" height="28" rx="8" fill="#1E40AF" />
        {/* Inner grid — data-dense hint */}
        <g opacity="0.18">
          <path d="M8 10H24M8 16H24M8 22H24M10 8V24M16 8V24M22 8V24" stroke="white" strokeWidth="0.9" strokeLinecap="round" />
        </g>
        {/* Radar sweep */}
        <path d="M16 16 L16 7 A9 9 0 0 1 23.5 11.5 Z" fill="white" opacity="0.92" />
        <circle cx="16" cy="16" r="3.2" fill="#D97706" stroke="white" strokeWidth="1.2" />
        <circle cx="16" cy="16" r="0.9" fill="white" />
        {/* Needle */}
        <path d="M16 16 L20.8 12.2" stroke="white" strokeWidth="1.6" strokeLinecap="round" />
        {/* Corner ticks */}
        <path d="M6 11V7H10M22 7H26V11M26 21V25H22M10 25H6V21" stroke="white" strokeWidth="1" strokeLinecap="round" opacity="0.7" />
      </svg>
      {withWordmark && (
        <div className="leading-none">
          <div className="font-semibold tracking-tight text-[15px] flex items-center gap-1">
            <span className="text-slate-900 dark:text-white" style={{ fontFamily: "var(--font-heading, 'Fira Code')" }}>DataPilot</span>
            <span className="bg-gradient-to-r from-[#1E40AF] to-[#3B82F6] bg-clip-text text-transparent font-bold">AI</span>
            <span className="ml-1.5 hidden sm:inline-flex items-center rounded-full bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-bold tracking-widest text-amber-600 dark:text-amber-400 ring-1 ring-amber-500/20">BETA</span>
          </div>
          <div className="text-[10px] tracking-[0.14em] font-medium text-slate-500 dark:text-slate-400 uppercase">Evidence • Security • Insight</div>
        </div>
      )}
    </div>
  )
}

export function DataPilotWordmark({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2", className)}>
      <DataPilotLogo size={28} />
      <span className="font-semibold tracking-tight text-[15px]">DataPilot AI</span>
    </div>
  )
}
