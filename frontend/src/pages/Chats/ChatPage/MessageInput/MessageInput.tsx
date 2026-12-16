import { chatSocket } from '@/shared/api/wsClient';
import { EXCEEDS_MAX_FILE_SIZE_MESSAGE, MAX_FILE_SIZE } from '@/shared/constants';
import { useUpdateMessage } from '@/shared/hooks/messages/useUpdateMessage';
import { useTypingEmitter } from '@/shared/lib/useTypingEmitter';
import { useAttachmentsStore, useChatAttachments } from '@/store/attachmentsStore';
import { useAuthStore } from '@/store/authStore';
import { getMessageMedia, useAttachmentsKey, useEditingSession, useEditingStore } from '@/store/editingStore';
import { BarChart3, Paperclip, Send } from 'lucide-react';
import { Popover } from 'radix-ui';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';
import CreatePollDialog from '../CreatePollDialog';
import type { PollDraft } from '../PollForm';

type Props = {
    onSend: (text: string, files: File[]) => void;
    onCreatePoll: (poll: PollDraft) => void;
    chatUUID: string;
};

const validateFiles = (files: File[]) => {
    const accepted: File[] = [];

    files.forEach(file => {
        if (file.size > MAX_FILE_SIZE) {
            toast.error(EXCEEDS_MAX_FILE_SIZE_MESSAGE(file.name));
            return;
        }

        accepted.push(file);
    });

    return accepted;
};

const MessageInput = ({ onSend, onCreatePoll, chatUUID }: Props) => {
    const [value, setValue] = useState('');
    const [pollOpen, setPollOpen] = useState(false);
    const [menuOpen, setMenuOpen] = useState(false);
    const inputRef = useRef<HTMLTextAreaElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const draftRef = useRef<string | null>(null);

    const { userUUID } = useAuthStore();

    const session = useEditingSession(chatUUID);
    const stopEditing = useEditingStore((s) => s.stop);
    const attachmentsKey = useAttachmentsKey(chatUUID);
    const attachments = useChatAttachments(attachmentsKey);
    const addAttachments = useAttachmentsStore(s => s.add);
    const clearAttachments = useAttachmentsStore(s => s.clear);
    const { mutate: updateMessage, isPending: isUpdating } = useUpdateMessage();

    const { handleChange, reset } = useTypingEmitter({
        onTyping: () => chatSocket.send({
            type: 'typing',
            data: {
                user_uuid: userUUID,
                chat_uuid: chatUUID,
            },
        }),
    });

    useLayoutEffect(() => {
        const el = inputRef.current;
        if (!el) return;

        el.style.height = 'auto';
        const border = el.offsetHeight - el.clientHeight;
        el.style.height = `${el.scrollHeight + border}px`;
    }, [value]);

    useEffect(() => {
        if (!session) return;
        if (draftRef.current === null) draftRef.current = value;
        setValue(session.message.message_text ?? '');
        inputRef.current?.focus();
    }, [session?.message.uuid]);

    const finishEdit = () => {
        stopEditing(chatUUID);
        setValue(draftRef.current ?? '');
        draftRef.current = null;
        reset();
    };

    useEffect(() => {
        const handleGlobalKeyDown = (e: KeyboardEvent) => {
            if (e.ctrlKey || e.metaKey || e.altKey) return;

            if (e.key.length !== 1 && e.key !== 'Backspace') return;

            const active = document.activeElement as HTMLElement | null;
            const isEditable =
                active instanceof HTMLInputElement ||
                active instanceof HTMLTextAreaElement ||
                active instanceof HTMLSelectElement ||
                active?.isContentEditable;

            if (isEditable) return;

            inputRef.current?.focus();
        };

        const handleGlobalPaste = (e: ClipboardEvent) => {
            const files = Array.from(e.clipboardData?.files ?? []);

            if (files.length > 0) {
                e.preventDefault();

                const accepted = validateFiles(files);

                if (accepted.length > 0) {
                    addAttachments(attachmentsKey, accepted);
                    inputRef.current?.focus();
                }

                return;
            }

            const active = document.activeElement;
            if (active instanceof HTMLInputElement || active instanceof HTMLTextAreaElement) return;

            inputRef.current?.focus();
        };

        window.addEventListener('keydown', handleGlobalKeyDown);
        window.addEventListener('paste', handleGlobalPaste);

        return () => {
            window.removeEventListener('keydown', handleGlobalKeyDown);
            window.removeEventListener('paste', handleGlobalPaste);
        };
    }, [attachmentsKey, addAttachments]);

    const handleFilesSelected = (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = Array.from(e.target.files ?? []);
        const accepted = validateFiles(files);

        if (accepted.length > 0) {
            addAttachments(attachmentsKey, accepted);
        }

        e.target.value = '';
        inputRef.current?.focus();
    };

    const handleSend = () => {
        const trimmed = value.trim();

        if (session) {
            if (isUpdating) return;

            const { message, removedMediaUuids } = session;
            const newFiles = attachments.map(a => a.file);
            const keptMedia = getMessageMedia(message).filter(m => !removedMediaUuids.includes(m.uuid));
            const hasOtherExtra = !!message.extra_data && message.extra_data.extra_data_type !== 'media';

            if (!trimmed && keptMedia.length === 0 && newFiles.length === 0 && !hasOtherExtra) return;

            const unchanged =
                trimmed === (message.message_text ?? '') &&
                newFiles.length === 0 &&
                removedMediaUuids.length === 0;

            if (unchanged) {
                finishEdit();
                return;
            }

            updateMessage(
                {
                    message_uuid: message.uuid,
                    message_text: trimmed,
                    to_add_files: newFiles,
                    to_remove_file_uuids: removedMediaUuids,
                },
                {
                    onSuccess: finishEdit,
                    onError: () => toast.error('Failed to edit message'),
                },
            );
            return;
        }

        if (!trimmed && attachments.length === 0) return;

        onSend(trimmed, attachments.map(a => a.file));
        setValue('');
        clearAttachments(chatUUID);
        reset();
    };

    const handleCreatePoll = (poll: PollDraft) => {
        onCreatePoll(poll);
        setPollOpen(false);
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            handleSend();
        }
        if (e.key === 'Escape' && session) {
            e.preventDefault();
            finishEdit();
        }
    };

    return (
        <>
            <div className="px-4 py-3.5 border-t border-[#1f1f23] flex items-start gap-2.5">
                <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    hidden
                    onChange={handleFilesSelected}
                />

                <Popover.Root open={menuOpen} onOpenChange={setMenuOpen}>
                    <Popover.Anchor asChild>
                        <button
                            type="button"
                            onClick={() => fileInputRef.current?.click()}
                            onContextMenu={(e) => {
                                e.preventDefault();
                                setMenuOpen(true);
                            }}
                            title="Attach file"
                            aria-label="Attach file"
                            className="w-10 h-10 rounded-[10px] bg-[#131316] border border-[#27272c] flex items-center justify-center shrink-0 text-[#a1a1aa] hover:text-[#f4f4f5] hover:bg-[#1a1a1d] transition-colors cursor-pointer"
                        >
                            <Paperclip size={17} />
                        </button>
                    </Popover.Anchor>

                    <Popover.Portal>
                        <Popover.Content
                            side="top"
                            align="start"
                            sideOffset={8}
                            collisionPadding={8}
                            className="z-50 min-w-52 rounded-xl border border-[#27272a] bg-[#141416] p-1 shadow-2xl shadow-black/50 outline-none"
                        >
                            <button
                                type="button"
                                onClick={() => {
                                    setMenuOpen(false);
                                    setPollOpen(true);
                                }}
                                className="flex w-full cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm text-[#f4f4f5] outline-none hover:bg-[#27272a] focus-visible:bg-[#27272a]"
                            >
                                <BarChart3 size={16} className="text-[#71717a]" />
                                <span className="flex-1 text-left">Create Poll</span>
                            </button>
                        </Popover.Content>
                    </Popover.Portal>
                </Popover.Root>

                <textarea
                    ref={inputRef}
                    rows={1}
                    value={value}
                    onChange={e => {
                        setValue(e.target.value);
                        if (!session) handleChange(e.target.value);
                    }}
                    onKeyDown={handleKeyDown}
                    placeholder="Message"
                    className="flex-1 min-w-0 min-h-10 max-h-40 resize-none overflow-y-auto rounded-[10px] bg-[#131316] border border-[#27272c] text-[#f4f4f5] px-3.5 py-[9px] text-sm leading-5 outline-none focus:border-[#3a3a40]"
                />

                <button
                    type="button"
                    onClick={handleSend}
                    disabled={isUpdating}
                    aria-label={session ? 'Save changes' : 'Send message'}
                    className="w-10 h-10 rounded-[10px] bg-[#f4f4f5] flex items-center justify-center shrink-0 hover:bg-[#d4d4d8] transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-default"
                >
                    <Send size={17} className="stroke-[#0a0a0b]" />
                </button>
            </div>

            <CreatePollDialog
                open={pollOpen}
                onClose={() => setPollOpen(false)}
                onSubmit={handleCreatePoll}
            />
        </>
    );
};

export default MessageInput;