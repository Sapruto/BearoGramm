type Props = {
    isOwn: boolean;
    text: string;
};

const MessageBubble = ({ isOwn, text }: Props) => {
    return (
        <div className={`rounded-xl rounded-bl-sm px-3 py-2 max-w-[320px] min-w-0 ${isOwn ? 'bg-[#f4f4f5]' : 'bg-[#1a1a1d]'}`}>
            <span className={`block text-sm wrap-break-word whitespace-pre-wrap ${isOwn ? 'text-[#0a0a0b]' : 'text-[#f4f4f5]'}`}>
                {text}
            </span>
        </div>
    )
}

export default MessageBubble