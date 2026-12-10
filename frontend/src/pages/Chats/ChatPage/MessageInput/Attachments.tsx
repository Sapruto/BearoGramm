import { useAttachmentsStore, useChatAttachments } from "@/store/attachmentsStore";
import { useAttachmentsKey } from "@/store/editingStore";
import { Attachment, AttachmentAction, AttachmentActions, AttachmentContent, AttachmentDescription, AttachmentGroup, AttachmentMedia, AttachmentTitle } from "@/vendor/ui/attachment"
import { FileTextIcon, XIcon } from "lucide-react"

const Attachments = ({ chatUUID }: { chatUUID: string }) => {
    const key = useAttachmentsKey(chatUUID);
    const items = useChatAttachments(key);
    const remove = useAttachmentsStore((s) => s.remove);

    if (items.length === 0) return null;

    return (
        <div className="px-4 mx-auto w-full">
            <AttachmentGroup className="w-full">
                {items.map((item) => (
                    <Attachment key={item.id} className="w-64">
                        {item.previewUrl ? (
                            <AttachmentMedia variant="image">
                                <img src={item.previewUrl} alt={item.name} />
                            </AttachmentMedia>
                        ) : (
                            <AttachmentMedia><FileTextIcon /></AttachmentMedia>
                        )}
                        <AttachmentContent>
                            <AttachmentTitle>{item.name}</AttachmentTitle>
                            <AttachmentDescription>{item.meta}</AttachmentDescription>
                        </AttachmentContent>
                        <AttachmentActions>
                            <AttachmentAction
                                aria-label={`Remove ${item.name}`}
                                onClick={() => remove(key, item.id)}
                            >
                                <XIcon />
                            </AttachmentAction>
                        </AttachmentActions>
                    </Attachment>
                ))}
            </AttachmentGroup>
        </div>
    );
};

export default Attachments