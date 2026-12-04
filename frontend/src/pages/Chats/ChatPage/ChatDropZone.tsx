import { useAttachmentsStore } from '@/store/attachmentsStore';
import { UploadCloud } from 'lucide-react';
import type { ReactNode } from 'react';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';

export const MAX_FILE_SIZE = 25 * 1024 * 1024;

type Props = {
    chatUUID: string;
    children: ReactNode;
};

const ChatDropZone = ({ chatUUID, children }: Props) => {
    const addAttachments = useAttachmentsStore((s) => s.add);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        noClick: true,
        noKeyboard: true,
        maxSize: MAX_FILE_SIZE,
        onDrop: (accepted, _rejections, event) => {
            if (event.type !== 'drop') return;
            if (accepted.length > 0) addAttachments(chatUUID, accepted);
        },
        onDropRejected: (rejections, event) => {
            if (event.type !== 'drop') return;

            rejections.forEach(({ file, errors }) => {
                if (errors.some(error => error.code === 'file-too-large')) {
                    toast.error(
                        `"${file.name}" exceeds the 25 MB size limit`,
                    );
                }
            });
        },
    });

    return (
        <div {...getRootProps()} className="relative h-full w-full outline-none">
            <input {...getInputProps()} tabIndex={-1} />
            {children}

            {isDragActive && (
                <div className="absolute inset-0 z-50 flex items-center justify-center bg-[#0a0a0b]/80 backdrop-blur-sm pointer-events-none">
                    <div className="m-4 flex h-[calc(100%-2rem)] w-[calc(100%-2rem)] flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed border-[#3a3a40] text-[#f4f4f5]">
                        <UploadCloud size={40} />
                        <span className="text-base font-medium">Release to upload the files</span>
                    </div>
                </div>
            )}
        </div>
    );
};

export default ChatDropZone;