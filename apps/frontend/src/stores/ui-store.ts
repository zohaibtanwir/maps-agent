import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';

interface UIState {
  theme: 'light' | 'dark' | 'system';
  sidebarOpen: boolean;
  mobileMenuOpen: boolean;
  notificationsEnabled: boolean;
}

interface UIActions {
  setTheme: (theme: UIState['theme']) => void;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleMobileMenu: () => void;
  setMobileMenuOpen: (open: boolean) => void;
  setNotificationsEnabled: (enabled: boolean) => void;
}

interface UIStore extends UIState, UIActions {}

export const useUIStore = create<UIStore>()(
  devtools(
    persist(
      (set) => ({
        // State
        theme: 'system',
        sidebarOpen: true,
        mobileMenuOpen: false,
        notificationsEnabled: true,

        // Actions
        setTheme: (theme) => {
          set({ theme }, false, 'setTheme');

          // Apply theme to document
          const root = window.document.documentElement;
          root.classList.remove('light', 'dark');

          if (theme === 'system') {
            const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches
              ? 'dark'
              : 'light';
            root.classList.add(systemTheme);
          } else {
            root.classList.add(theme);
          }
        },

        toggleSidebar: () => {
          set((state) => ({ sidebarOpen: !state.sidebarOpen }), false, 'toggleSidebar');
        },

        setSidebarOpen: (open) => {
          set({ sidebarOpen: open }, false, 'setSidebarOpen');
        },

        toggleMobileMenu: () => {
          set((state) => ({ mobileMenuOpen: !state.mobileMenuOpen }), false, 'toggleMobileMenu');
        },

        setMobileMenuOpen: (open) => {
          set({ mobileMenuOpen: open }, false, 'setMobileMenuOpen');
        },

        setNotificationsEnabled: (enabled) => {
          set({ notificationsEnabled: enabled }, false, 'setNotificationsEnabled');
        },
      }),
      {
        name: 'ui-store',
        partialize: (state) => ({
          theme: state.theme,
          notificationsEnabled: state.notificationsEnabled,
        }),
      }
    ),
    {
      name: 'ui-store',
    }
  )
);