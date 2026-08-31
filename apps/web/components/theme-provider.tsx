"use client"
import * as React from "react"

type Theme = "light" | "dark" | "system"

type ThemeContextType = {
  theme: Theme
  setTheme: (t: Theme) => void
  resolvedTheme: "light" | "dark"
}

const ThemeContext = React.createContext<ThemeContextType | undefined>(undefined)

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = React.useState<Theme>("system")
  const [resolved, setResolved] = React.useState<"light" | "dark">("light")

  // Load saved preference
  React.useEffect(() => {
    const saved = localStorage.getItem("datapilot-theme") as Theme | null
    if (saved) setThemeState(saved)
  }, [])

  // Resolve system and apply class
  React.useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)")
    const getResolved = (t: Theme): "light" | "dark" => {
      if (t === "system") return media.matches ? "dark" : "light"
      return t
    }
    const apply = (t: Theme) => {
      const r = getResolved(t)
      setResolved(r)
      document.documentElement.classList.remove("light", "dark")
      document.documentElement.classList.add(r)
      // For Tailwind darkMode class
      if (r === "dark") document.documentElement.classList.add("dark")
    }
    apply(theme)
    const listener = () => {
      if (theme === "system") apply("system")
    }
    media.addEventListener("change", listener)
    return () => media.removeEventListener("change", listener)
  }, [theme])

  const setTheme = (t: Theme) => {
    localStorage.setItem("datapilot-theme", t)
    setThemeState(t)
  }

  return (
    <ThemeContext.Provider value={{ theme, setTheme, resolvedTheme: resolved }}>
      {children}
    </ThemeContext.Provider>
  )
}

export function useTheme() {
  const ctx = React.useContext(ThemeContext)
  if (!ctx) throw new Error("useTheme must be inside ThemeProvider")
  return ctx
}
