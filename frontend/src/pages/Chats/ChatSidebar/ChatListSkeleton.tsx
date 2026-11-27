import { ChatListItemSkeleton } from './ChatListItemSkeleton';

const NAME_WIDTHS = [96, 128, 80, 112, 104, 140, 88, 120];

type Props = {
    count?: number;
};

export const ChatListSkeleton = ({ count = 8 }: Props) => (
    <>
        {Array.from({ length: count }, (_, i) => (
            <ChatListItemSkeleton key={i} nameWidth={NAME_WIDTHS[i % NAME_WIDTHS.length]} />
        ))}
    </>
);