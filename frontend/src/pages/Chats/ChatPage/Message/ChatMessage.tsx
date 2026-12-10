import type { MessageEntity } from '@/shared/api/messages';
import * as ContextMenu from '@radix-ui/react-context-menu';
import { Copy, Pencil, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { ConfirmDialog } from '../../../../shared/components/ConfirmDialog';
import ProfileTrigger from '../../../../shared/components/ProfileCard/ProfileTrigger';
import { useDeleteMessage } from '../../../../shared/hooks/messages/useDeleteMessage';
import { formatMessageTime } from '../../../../shared/lib/formatMessageTime';
import ExtraDataRenderer from './ExtraData/ExtraDataRenderer';
import MessageBubble from './MessageBubble';
import toast from 'react-hot-toast';
import { useEditingStore } from '@/store/editingStore';

type Props = {
    msg: MessageEntity;
    isOwn: boolean;
    avatarUrl?: string;
    isFirst: boolean;
    isLast: boolean;
};

const ChatMessage = ({
    msg,
    isOwn,
    avatarUrl,
    isFirst,
    isLast
}: Props) => {
    const { label, fullDate, iso } = formatMessageTime(Date.parse(msg.created_at));
    const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
    const { mutate: deleteMessage, isPending } = useDeleteMessage();
    const startEditing = useEditingStore((s) => s.start);

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(msg.message_text);
            toast.success("Copied");
        } catch (e) {
            console.error('Failed to copy message', e);
        }
    };

    const handleDelete = () => {
        deleteMessage(
            msg.uuid,
            { onSuccess: () => setDeleteDialogOpen(false) },
        );
    };

    const handleEdit = () => startEditing(msg.chat_uuid, msg);

    return (
        <>
            <div className={`flex flex-col items-start ${isFirst || isLast ? 'gap-1' : 'gap-0'}`}>
                <div className="flex gap-2 items-start min-w-0 max-w-full">
                    {isFirst ? (
                        <ProfileTrigger userUUID={msg.user_uuid} side="right">
                            <img
                                src={avatarUrl}
                                className={`w-7 h-7 rounded-full object-cover shrink-0 ${!msg.message_text ? 'mt-2' : ''}`}
                            />
                        </ProfileTrigger>
                    ) : (
                        <div className="w-7 shrink-0" />
                    )}

                    <ContextMenu.Root>
                        <ContextMenu.Trigger asChild>
                            <div className="flex flex-col items-start">
                                {msg.message_text && (
                                    <MessageBubble isOwn={isOwn} text={msg.message_text} />
                                )}

                                {msg.extra_data && (
                                    <div className={`w-full max-w-[320px] ${msg.message_text ? 'mt-1' : 'py-2'}`}>
                                        <ExtraDataRenderer extraData={msg.extra_data} />
                                    </div>
                                )}
                            </div>
                        </ContextMenu.Trigger>

                        <ContextMenu.Portal>
                            <ContextMenu.Content
                                collisionPadding={8}
                                className="z-50 min-w-52 rounded-xl border border-[#27272a] bg-[#141416] p-1 shadow-2xl shadow-black/50"
                            >
                                <ContextMenu.Item
                                    onSelect={handleCopy}
                                    className="flex cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm text-[#f4f4f5] outline-none data-highlighted:bg-[#27272a]"
                                >
                                    <Copy size={16} className="text-[#71717a]" />
                                    <span className="flex-1">Copy</span>
                                </ContextMenu.Item>

                                {isOwn && (
                                    <>
                                        <ContextMenu.Separator className="my-1 h-px bg-[#27272a]" />

                                        <ContextMenu.Item
                                            onSelect={handleEdit}
                                            className="flex cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm text-[#f4f4f5] outline-none data-highlighted:bg-[#27272a]"
                                        >
                                            <Pencil size={16} className="text-[#71717a]" />
                                            <span className="flex-1">Edit</span>
                                        </ContextMenu.Item>

                                        <ContextMenu.Item
                                            onSelect={() => setDeleteDialogOpen(true)}
                                            className="flex cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm text-red-400 outline-none data-highlighted:bg-red-500/10"
                                        >
                                            <Trash2 size={16} />
                                            <span className="flex-1">Delete</span>
                                        </ContextMenu.Item>
                                    </>
                                )}
                            </ContextMenu.Content>
                        </ContextMenu.Portal>
                    </ContextMenu.Root>
                </div>

                {isLast && (
                    <time
                        dateTime={iso}
                        tabIndex={0}
                        className="group relative ml-9 cursor-default text-[11px] text-[#5f5f66] outline-none"
                    >
                        {label}{msg.updated_at && ' · edited'}
                        <span
                            role="tooltip"
                            className="pointer-events-none absolute bottom-full left-0 z-10 mb-1.5 whitespace-nowrap rounded-md border border-[#2a2a2e] bg-[#1a1a1d] px-2 py-1 text-[11px] text-[#f4f4f5] opacity-0 shadow-lg transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100"
                        >
                            {fullDate}
                        </span>
                    </time>
                )}
            </div>

            {isOwn && (
                <ConfirmDialog
                    open={deleteDialogOpen}
                    title="Delete this message?"
                    description="This will permanently delete the message."
                    icon={Trash2}
                    confirmLabel="Delete"
                    pendingLabel="Deleting..."
                    tone="danger"
                    isPending={isPending}
                    onConfirm={handleDelete}
                    onClose={() => setDeleteDialogOpen(false)}
                />
            )}
        </>
    );
};

export default ChatMessage;