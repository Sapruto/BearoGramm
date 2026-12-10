import { getMessageMedia, useEditingSession, useEditingStore } from '@/store/editingStore';
import { Attachment, AttachmentAction, AttachmentActions, AttachmentContent, AttachmentDescription, AttachmentGroup, AttachmentMedia, AttachmentTitle } from '@/vendor/ui/attachment';
import { FileTextIcon, Pencil, Undo2, X, XIcon } from 'lucide-react';

type MediaView = { uuid: string; url?: string; name?: string; filename?: string; mime_type?: string };

const EditingBar = ({ chatUUID }: { chatUUID: string }) => {
    const session = useEditingSession(chatUUID);
    const stop = useEditingStore((s) => s.stop);
    const toggleRemove = useEditingStore((s) => s.toggleRemoveMedia);

    console.log(session)

    if (!session) return null;

    const { message, removedMediaUuids } = session;
    const media = getMessageMedia(message) as MediaView[];

    return (
        <div className="w-full border-t border-[#1f1f23] bg-[#0f0f11] px-4 py-2.5 flex flex-col gap-2.5">
            <div className="flex items-center gap-2.5">
                <Pencil size={15} className="text-[#71717a] shrink-0" />

                <div className="flex-1 min-w-0 border-l-2 border-[#3a3a40] pl-2.5">
                    <div className="text-[11px] font-medium text-[#a1a1aa]">Editing message</div>
                    <div className="text-xs text-[#71717a] truncate">
                        {message.message_text || 'Attachment'}
                    </div>
                </div>

                <button
                    type="button"
                    onClick={() => stop(chatUUID)}
                    title="Cancel (Esc)"
                    aria-label="Cancel editing"
                    className="w-7 h-7 rounded-md flex items-center justify-center text-[#71717a] hover:text-[#f4f4f5] hover:bg-[#1a1a1d] transition-colors cursor-pointer"
                >
                    <X size={15} />
                </button>
            </div>

            {media.length > 0 && (
                <AttachmentGroup className="w-full">
                    {media.map((m) => {
                        const removed = removedMediaUuids.includes(m.uuid);
                        const name = m.filename ?? m.name ?? 'File';
                        const isImage = m.mime_type?.startsWith('image/') && m.url;

                        return (
                            <Attachment key={m.uuid} className={`w-64 transition-opacity ${removed ? 'opacity-40' : ''}`}>
                                {isImage ? (
                                    <AttachmentMedia variant="image">
                                        <img src={m.url} alt={name} />
                                    </AttachmentMedia>
                                ) : (
                                    <AttachmentMedia><FileTextIcon /></AttachmentMedia>
                                )}
                                <AttachmentContent>
                                    <AttachmentTitle className={removed ? 'line-through' : ''}>{name}</AttachmentTitle>
                                    <AttachmentDescription>{removed ? 'Will be removed' : 'Attached'}</AttachmentDescription>
                                </AttachmentContent>
                                <AttachmentActions>
                                    <AttachmentAction
                                        aria-label={removed ? `Restore ${name}` : `Remove ${name}`}
                                        onClick={() => toggleRemove(chatUUID, m.uuid)}
                                    >
                                        {removed ? <Undo2 /> : <XIcon />}
                                    </AttachmentAction>
                                </AttachmentActions>
                            </Attachment>
                        );
                    })}
                </AttachmentGroup>
            )}
        </div>
    );
};

export default EditingBar;