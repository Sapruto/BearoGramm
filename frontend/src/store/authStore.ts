import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { queryClient } from '../shared/api/queryClient';
import { queryKeys } from '../shared/lib/queryKeys';

export type AuthType = 'phone' | 'email';

type AuthStore = {
    authType: AuthType;
    setAuthType: (authType: AuthType) => void;

    email: string;
    setEmail: (email: string) => void;

    phone: string;
    setPhone: (phone: string) => void;

    authToken: string;
    setAuthToken: (authToken: string) => void;

    token: string | null;
    userUUID: string | null;
    setToken: (token: string) => void;
    setUserUUID: (userUUID: string) => void;
    logout: () => void;

    isLoggedIn: () => boolean;
};

export const useAuthStore = create<AuthStore>()(
    persist(
        (set, get) => ({
            authType: 'phone',
            setAuthType: (authType) => set({ authType }),

            email: '',
            setEmail: (email) => set({ email }),

            phone: '',
            setPhone: (phone) => set({ phone }),

            authToken: '',
            setAuthToken: (authToken) => set({ authToken }),

            token: null,
            userUUID: null,
            setToken: (token) => set({ token }),
            setUserUUID: (userUUID) => set({ userUUID }),
            logout: () => {
                const { token } = get();
                if (token === null)
                    return;

                queryClient.removeQueries({ queryKey: queryKeys.myProfile });
                set({ token: null, userUUID: null, phone: '' });
            },

            isLoggedIn: () => {
                const state = get();
                return Boolean(state.token && state.userUUID);
            },
        }),
        {
            name: 'auth-storage',
            partialize: (state) => ({ token: state.token, userUUID: state.userUUID }),
        }
    )
);