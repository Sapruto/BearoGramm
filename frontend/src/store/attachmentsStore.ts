import { formatBytes } from '@/shared/lib/formatBytes';
import { create } from 'zustand';

export type DraftAttachment = {
    id: string;
    file: File;
    name: string;
    meta: string;
    previewUrl?: string;
};

const EMPTY: DraftAttachment[] = [];

type AttachmentsState = {
    byChat: Record<string, DraftAttachment[]>;
    add: (chatUUID: string, files: File[]) => void;
    remove: (chatUUID: string, id: string) => void;
    clear: (chatUUID: string) => void;
};

export const useAttachmentsStore = create<AttachmentsState>((set, get) => ({
    byChat: {},

    add: (chatUUID, files) =>
        set((s) => ({
            byChat: {
                ...s.byChat,
                [chatUUID]: [
                    ...(s.byChat[chatUUID] ?? EMPTY),
                    ...files.map((file) => ({
                        id: crypto.randomUUID(),
                        file,
                        name: file.name,
                        meta: formatBytes(file.size),
                        previewUrl: file.type.startsWith('image/') ? URL.createObjectURL(file) : undefined,
                    })),
                ],
            },
        })),

    remove: (chatUUID, id) => {
        const item = get().byChat[chatUUID]?.find((a) => a.id === id);
        if (item?.previewUrl) URL.revokeObjectURL(item.previewUrl);
        set((s) => ({
            byChat: {
                ...s.byChat,
                [chatUUID]: (s.byChat[chatUUID] ?? EMPTY).filter((a) => a.id !== id),
            },
        }));
    },

    clear: (chatUUID) => {
        get().byChat[chatUUID]?.forEach((a) => a.previewUrl && URL.revokeObjectURL(a.previewUrl));
        set((s) => {
            const { [chatUUID]: _, ...rest } = s.byChat;
            return { byChat: rest };
        });
    },
}));

export const useChatAttachments = (chatUUID: string) =>
    useAttachmentsStore((s) => s.byChat[chatUUID] ?? EMPTY);