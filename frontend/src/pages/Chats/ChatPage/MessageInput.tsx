import { chatSocket } from '@/shared/api/wsClient';
import { useTypingEmitter } from '@/shared/lib/useTypingEmitter';
import { useAttachmentsStore, useChatAttachments } from '@/store/attachmentsStore';
import { useAuthStore } from '@/store/authStore';
import { Paperclip, Send } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';

type Props = {
    onSend: (text: string, files: File[]) => void;
    chatUUID: string;
};

const MAX_FILE_SIZE = 25 * 1024 * 1024;

const validateFiles = (files: File[]) => {
    const accepted: File[] = [];

    files.forEach(file => {
        if (file.size > MAX_FILE_SIZE) {
            toast.error(
                `"${file.name}" exceeds the 25 MB size limit`,
            );
            return;
        }

        accepted.push(file);
    });

    return accepted;
};

const MessageInput = ({ onSend, chatUUID }: Props) => {
    const [value, setValue] = useState('');
    const inputRef = useRef<HTMLInputElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const { userUUID } = useAuthStore();
    const attachments = useChatAttachments(chatUUID);
    const addAttachments = useAttachmentsStore(s => s.add);
    const clearAttachments = useAttachmentsStore(s => s.clear);

    const { handleChange, reset } = useTypingEmitter({
        onTyping: () => chatSocket.send({
            type: 'typing',
            data: {
                user_uuid: userUUID,
                chat_uuid: chatUUID,
            },
        }),
    });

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
                    addAttachments(chatUUID, accepted);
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
    }, [chatUUID, addAttachments]);

    const handleFilesSelected = (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = Array.from(e.target.files ?? []);
        const accepted = validateFiles(files);

        if (accepted.length > 0) {
            addAttachments(chatUUID, accepted);
        }

        e.target.value = '';
        inputRef.current?.focus();
    };

    const handleSend = () => {
        const trimmed = value.trim();

        if (!trimmed && attachments.length === 0) return;

        onSend(trimmed, attachments.map(a => a.file));
        setValue('');
        clearAttachments(chatUUID);
        reset();
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            handleSend();
        }
    };

    return (
        <div className="px-4 py-3.5 border-t border-[#1f1f23] flex items-center gap-2.5">
            <input
                ref={fileInputRef}
                type="file"
                multiple
                hidden
                onChange={handleFilesSelected}
            />

            <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                title="Attach file"
                aria-label="Attach file"
                className="w-10 h-10 rounded-[10px] bg-[#131316] border border-[#27272c] flex items-center justify-center shrink-0 text-[#a1a1aa] hover:text-[#f4f4f5] hover:bg-[#1a1a1d] transition-colors cursor-pointer"
            >
                <Paperclip size={17} />
            </button>

            <input
                ref={inputRef}
                type="text"
                value={value}
                onChange={e => {
                    setValue(e.target.value);
                    handleChange(e.target.value);
                }}
                onKeyDown={handleKeyDown}
                placeholder="Message"
                className="flex-1 h-10 rounded-[10px] bg-[#131316] border border-[#27272c] text-[#f4f4f5] px-3.5 text-sm outline-none focus:border-[#3a3a40]"
            />

            <button
                onClick={handleSend}
                className="w-10 h-10 rounded-[10px] bg-[#f4f4f5] flex items-center justify-center shrink-0 hover:bg-[#d4d4d8] transition-colors cursor-pointer"
            >
                <Send size={17} className="stroke-[#0a0a0b]" />
            </button>
        </div>
    );
};

export default MessageInput;