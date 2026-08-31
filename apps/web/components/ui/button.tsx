import * as React from "react"
import { cn } from "@/lib/utils"

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "primary" | "secondary" | "outline" | "ghost" | "accent" | "destructive"
  size?: "default" | "sm" | "lg" | "icon"
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "default", ...props }, ref) => {
    const variants: Record<string, string> = {
      // Primary: electric indigo gradient with glow, premium SaaS
      default:
        "bg-gradient-to-br from-violet to-primary text-white shadow-premium hover:shadow-glow border border-primary/20 btn-press focus-glow",
      primary:
        "bg-gradient-to-br from-[#4F46E5] via-[#6366F1] to-[#7C3AED] text-white shadow-premium hover:shadow-glow border border-white/10 btn-press focus-glow",
      // Secondary: glass subtle
      secondary:
        "glass text-foreground hover:bg-card shadow-sm btn-press",
      outline:
        "border border-border bg-card/50 backdrop-blur hover:bg-card hover:border-primary/20 shadow-sm btn-press",
      ghost: "hover:bg-muted text-muted-foreground hover:text-foreground btn-press",
      accent:
        "bg-gradient-to-br from-amber-500 to-orange-500 text-white shadow-premium hover:shadow-glow-amber border border-amber-500/20 btn-press focus-glow",
      destructive:
        "bg-gradient-to-br from-red-600 to-red-500 text-white shadow-sm hover:shadow-md btn-press",
    }
    const sizes: Record<string, string> = {
      default: "h-10 px-5 py-2 text-sm font-medium rounded-xl",
      sm: "h-8 rounded-lg px-3.5 text-xs font-medium",
      lg: "h-11 rounded-xl px-7 text-[15px] font-medium",
      icon: "h-10 w-10 rounded-xl",
    }
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center whitespace-nowrap transition-[transform,box-shadow,background,border-color,opacity] duration-200 ease-out focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50",
          "hover:translate-y-[-1px] active:translate-y-[0px]",
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"
