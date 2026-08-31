"use client"
import { create } from "zustand"
import { persist } from "zustand/middleware"

interface AuthState {
  token: string | null
  refresh: string | null
  user: any | null
  organizationId: string | null
  setAuth: (t: string, r: string, u: any) => void
  setOrg: (id: string) => void
  logout: () => void
}
export const useAuthStore = create<AuthState>()(persist(
  (set) => ({
    token: null, refresh: null, user: null, organizationId: null,
    setAuth: (token, refresh, user) => set({ token, refresh, user, organizationId: user?.organizations?.[0]?.id || null }),
    setOrg: (organizationId) => set({ organizationId }),
    logout: () => set({ token: null, refresh: null, user: null, organizationId: null }),
  }),
  { name: "datapilot-auth" }
))
