import { User } from 'lucide-react';
import { useEffect, useRef } from 'react';
import type { PersonalChat } from '../../../shared/api/personal';
import { useGetPersonalChats } from '../../../shared/hooks/personal/useGetPersonalChats';
import { ChatListItem } from './ChatListItem';
import ProfileWidget from './ProfileWidget';
import { ChatListSkeleton } from './ChatListSkeleton';

type Props = {
    activeChatId: string | null;
    onSelectAddFriend: () => void;
    onSelectChat: (id: string) => void;
}

const ChatSidebar = ({ activeChatId, onSelectAddFriend, onSelectChat }: Props) => {
    const { data, isLoading, fetchNextPage, hasNextPage, isFetchingNextPage } = useGetPersonalChats();
    const scrollContainerRef = useRef<HTMLDivElement>(null);
    const sentinelRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const root = scrollContainerRef.current;
        const sentinel = sentinelRef.current;
        if (!root || !sentinel) return;

        const observer = new IntersectionObserver(
            ([entry]) => {
                if (entry.isIntersecting && hasNextPage && !isFetchingNextPage) {
                    fetchNextPage();
                }
            },
            { root, threshold: 0 }
        );

        observer.observe(sentinel);
        return () => observer.disconnect();
    }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

    const chats = data?.pages.flatMap((page) => page.items) ?? [];

    return (
        <div className="w-full h-screen bg-[#131316] border-r border-[#1f1f23] p-4 flex flex-col">
            <div className='h-full flex flex-col overflow-y-auto min-h-0'>
                <div>
                    <button
                        onClick={onSelectAddFriend}
                        className="w-full h-9 flex items-center justify-center gap-1.5 rounded-lg border border-[#27272c] text-[#f4f4f5] text-sm font-medium hover:bg-[#1a1a1d] transition-colors cursor-pointer mb-4"
                    >
                        <User size={16} />
                        Friends
                    </button>
                </div>


                <div className="flex items-center gap-2 mb-3">
                    <span className="text-[13px] text-[#8b8b93] whitespace-nowrap">Friends</span>
                    <div className="flex-1 h-px bg-[#27272c]" />
                </div>

                <div
                    ref={scrollContainerRef}
                    className="flex flex-col gap-0.5 flex-1"
                >
                    {isLoading ? (
                        <ChatListSkeleton count={8} />
                    ) : (
                        chats
                            .toSorted((a, b) => Date.parse(b.last_message_at ?? b.created_at) - Date.parse(a.last_message_at ?? a.created_at))
                            .map((chat: PersonalChat) => (
                                <ChatListItem
                                    key={chat.uuid}
                                    chat={chat}
                                    isActive={activeChatId === chat.uuid}
                                    onSelect={onSelectChat}
                                />
                            ))
                    )}

                    <div ref={sentinelRef} className="shrink-0" />

                    {isFetchingNextPage && <ChatListSkeleton count={2} />}
                </div>
            </div>

            <ProfileWidget />
        </div>
    );
};

export default ChatSidebar;