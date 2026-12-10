import type { GetMessagesResponse, MessageEntity } from "@/shared/api/messages";
import type { InfiniteData, QueryClient } from "@tanstack/react-query";
import { queryKeys } from "../queryKeys";

export function addMessageToCache(queryClient: QueryClient, chatUUID: string, message: MessageEntity) {
    queryClient.setQueryData<InfiniteData<GetMessagesResponse>>(
        queryKeys.messagesChat(chatUUID),
        (old) => {
            if (!old) return old;

            const exists = old.pages.some(p =>
                p.messages.some(m => m.uuid === message.uuid)
            );
            if (exists) return old;

            const pages = [...old.pages];
            const firstPage = pages[0];

            pages[0] = {
                ...firstPage,
                messages: [message, ...firstPage.messages],
            };

            return { ...old, pages };
        }
    );
}