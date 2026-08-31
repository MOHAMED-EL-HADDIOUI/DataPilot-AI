"use client"
import { Moon, Sun, Monitor } from "lucide-react"
import { useTheme } from "./theme-provider"
import { Button } from "./ui/button"

export function ThemeToggle({ variant = "ghost" }: { variant?: "ghost" | "outline" }) {
  const { theme, setTheme, resolvedTheme } = useTheme()
  const cycle = () => {
    const order: ("light" | "dark" | "system")[] = ["light", "dark", "system"]
    const idx = order.indexOf(theme)
    setTheme(order[(idx + 1) % order.length])
  }
  return (
    <Button
      variant={variant as any}
      size="icon"
      onClick={cycle}
      title={`Theme: ${theme} (resolved ${resolvedTheme}) — click to cycle light → dark → system`}
      aria-label="Toggle theme"
      className="h-9 w-9"
    >
      {resolvedTheme === "dark" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
      <span className="sr-only">Toggle theme</span>
    </Button>
  )
}

export function ThemeSelect() {
  const { theme, setTheme } = useTheme()
  return (
    <select
      value={theme}
      onChange={(e) => setTheme(e.target.value as any)}
      className="h-9 rounded-md border bg-white dark:bg-zinc-900 px-3 text-sm"
      title="Select theme"
    >
      <option value="light">Light</option>
      <option value="dark">Dark</option>
      <option value="system">System</option>
    </select>
  )
}
