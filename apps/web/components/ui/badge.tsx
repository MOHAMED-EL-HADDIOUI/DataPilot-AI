import * as React from "react"
import { cn } from "@/lib/utils"

export function Badge({
  className,
  variant = "default",
  ...p
}: React.HTMLAttributes<HTMLDivElement> & { variant?: "default" | "secondary" | "outline" | "success" | "warning" | "glass" | "indigo" }) {
  const v: Record<string, string> = {
    default: "bg-primary text-primary-foreground shadow-sm border border-primary/20",
    secondary: "bg-muted text-muted-foreground border border-border",
    outline: "border border-border bg-card/50 backdrop-blur text-foreground",
    success: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20 backdrop-blur",
    warning: "bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/20 backdrop-blur",
    glass: "glass text-foreground border border-border/60 backdrop-blur",
    indigo: "bg-gradient-to-br from-violet to-primary text-white border border-white/10 shadow-glow",
  }
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold tracking-tight transition-colors",
        v[variant],
        className
      )}
      {...p}
    />
  )
}
