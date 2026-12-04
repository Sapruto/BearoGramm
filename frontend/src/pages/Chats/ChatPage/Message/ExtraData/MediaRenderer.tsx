import type { MediaDTO } from "@/shared/api/media";
import type { MediaExtraData } from "@/shared/api/messages";
import { Attachment, AttachmentContent, AttachmentDescription, AttachmentMedia, AttachmentTitle, AttachmentTrigger } from "@/vendor/ui/attachment";
import { FileIcon } from "lucide-react";
import { useMemo, useState } from "react";
import Lightbox from "yet-another-react-lightbox";
import "yet-another-react-lightbox/styles.css";

type Props = {
    media: MediaExtraData;
};

const isImage = (m: MediaDTO) => m.content_type?.startsWith("image/") ?? false;
const isVideo = (m: MediaDTO) => m.content_type?.startsWith("video/") ?? false;
const isAudio = (m: MediaDTO) => m.content_type?.startsWith("audio/") ?? false;

const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    const units = ["KB", "MB", "GB", "TB"];
    let value = bytes / 1024;
    let i = 0;
    while (value >= 1024 && i < units.length - 1) {
        value /= 1024;
        i++;
    }
    return `${value.toFixed(value < 10 ? 1 : 0)} ${units[i]}`;
};

const gridClass = (count: number) => {
    if (count === 1) return "grid-cols-1";
    return "grid-cols-2";
};

const MediaRenderer = ({ media }: Props) => {
    const [lightboxIndex, setLightboxIndex] = useState(-1);

    const { images, videos, audios, files } = useMemo(() => {
        const a = media.attachments;
        return {
            images: a.filter(isImage),
            videos: a.filter(isVideo),
            audios: a.filter(isAudio),
            files: a.filter((m) => !isImage(m) && !isVideo(m) && !isAudio(m)),
        };
    }, [media.attachments]);

    return (
        <div className="flex max-w-sm flex-col gap-2">
            {images.length > 0 && (
                <div
                    className={`grid gap-1 overflow-hidden rounded-lg ${gridClass(images.length)}`}
                >
                    {images.map((img, i) => {
                        const wide = images.length > 2 && images.length % 2 === 1 && i === 0;
                        return (
                            <button
                                key={img.uuid}
                                type="button"
                                onClick={() => setLightboxIndex(i)}
                                className={`overflow-hidden ${wide ? "col-span-2" : ""}`}
                            >
                                <img
                                    src={img.url}
                                    alt={img.filename}
                                    loading="lazy"
                                    className={`w-full object-cover ${images.length === 1
                                        ? "max-h-80"
                                        : wide
                                            ? "aspect-video"
                                            : "aspect-square"
                                        }`}
                                />
                            </button>
                        );
                    })}
                </div>
            )}

            {videos.map((v) => (
                <video
                    key={v.uuid}
                    src={v.url}
                    controls
                    preload="metadata"
                    className="max-h-80 w-full rounded-lg"
                />
            ))}

            {audios.map((a) => (
                <div key={a.uuid} className="flex flex-col gap-1">
                    <span className="truncate text-xs opacity-70">{a.filename}</span>
                    <audio src={a.url} controls preload="metadata" className="w-full" />
                </div>
            ))}

            {files.map((f) => (
                <Attachment key={f.uuid} size="default" className="min-w-64">
                    <AttachmentMedia>
                        <FileIcon />
                    </AttachmentMedia>
                    <AttachmentContent>
                        <AttachmentTitle>{f.filename}</AttachmentTitle>
                        <AttachmentDescription>{formatBytes(f.size)}</AttachmentDescription>
                    </AttachmentContent>
                    <AttachmentTrigger asChild>
                        <a
                            href={f.url}
                            download={f.filename}
                            target="_blank"
                            rel="noreferrer"
                            aria-label={`Download ${f.filename}`}
                        />
                    </AttachmentTrigger>
                </Attachment>
            ))}

            <Lightbox
                open={lightboxIndex >= 0}
                index={lightboxIndex}
                close={() => setLightboxIndex(-1)}
                slides={images.map((i) => ({ src: i.url, alt: i.filename }))}
                controller={{ closeOnBackdropClick: true }}
                carousel={{ finite: true }}
                styles={{
                    container: { backgroundColor: "rgba(0, 0, 0, 0.6)" },
                }}
            />
        </div>
    );
};

export default MediaRenderer;