import type { MessageEntity } from '@/shared/api/messages';
import type { MediaDTO } from '@/shared/api/media';
import { create } from 'zustand';
import { useAttachmentsStore } from './attachmentsStore';

export const editAttachmentsKey = (chatUUID: string) => `edit:${chatUUID}`;

type EditingSession = {
    message: MessageEntity;
    removedMediaUuids: string[];
};

type EditingState = {
    sessions: Record<string, EditingSession | undefined>;
    start: (chatUUID: string, msg: MessageEntity) => void;
    stop: (chatUUID: string) => void;
    toggleRemoveMedia: (chatUUID: string, mediaUuid: string) => void;
};

export const getMessageMedia = (msg: MessageEntity): MediaDTO[] =>
    msg.extra_data?.extra_data_type === 'media' ? msg.extra_data.payload.attachments ?? [] : [];

export const useEditingStore = create<EditingState>((set) => ({
    sessions: {},

    start: (chatUUID, message) => {
        useAttachmentsStore.getState().clear(editAttachmentsKey(chatUUID));
        set((s) => ({
            sessions: { ...s.sessions, [chatUUID]: { message, removedMediaUuids: [] } },
        }));
    },

    stop: (chatUUID) => {
        useAttachmentsStore.getState().clear(editAttachmentsKey(chatUUID));
        set((s) => {
            const sessions = { ...s.sessions };
            delete sessions[chatUUID];
            return { sessions };
        });
    },

    toggleRemoveMedia: (chatUUID, mediaUuid) =>
        set((s) => {
            const session = s.sessions[chatUUID];
            if (!session) return s;

            const removed = session.removedMediaUuids;
            const next = removed.includes(mediaUuid)
                ? removed.filter((id) => id !== mediaUuid)
                : [...removed, mediaUuid];

            return {
                sessions: { ...s.sessions, [chatUUID]: { ...session, removedMediaUuids: next } },
            };
        }),
}));

export const useEditingSession = (chatUUID: string) =>
    useEditingStore((s) => s.sessions[chatUUID]);

export const useAttachmentsKey = (chatUUID: string) =>
    useEditingStore((s) => (s.sessions[chatUUID] ? editAttachmentsKey(chatUUID) : chatUUID));