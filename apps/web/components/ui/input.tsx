import * as React from "react"
import { cn } from "@/lib/utils"

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...props }, ref) => (
    <input
      type={type}
      className={cn(
        "flex h-11 w-full rounded-xl border border-input glass-subtle px-3.5 py-2 text-sm",
        "placeholder:text-muted-foreground/60 shadow-sm",
        "transition-[border-color,box-shadow,background] duration-200 ease-out",
        "focus-visible:outline-none focus-visible:border-primary/40 focus-visible:shadow-glow focus-visible:bg-card",
        "disabled:cursor-not-allowed disabled:opacity-50",
        className
      )}
      ref={ref}
      {...props}
    />
  )
)
Input.displayName = "Input"

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => (
    <textarea
      className={cn(
        "flex min-h-[80px] w-full rounded-xl border border-input glass-subtle px-3.5 py-3 text-sm",
        "placeholder:text-muted-foreground/60 shadow-sm",
        "transition-[border-color,box-shadow,background] duration-200 ease-out",
        "focus-visible:outline-none focus-visible:border-primary/40 focus-visible:shadow-glow focus-visible:bg-card",
        "disabled:cursor-not-allowed disabled:opacity-50",
        className
      )}
      ref={ref}
      {...props}
    />
  )
)
Textarea.displayName = "Textarea"
