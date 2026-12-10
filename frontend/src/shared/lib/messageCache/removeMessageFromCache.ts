import type { GetMessagesResponse } from "@/shared/api/messages";
import type { QueryClient, InfiniteData } from "@tanstack/react-query";
import { queryKeys } from "../queryKeys";

export function removeMessageFromCache(queryClient: QueryClient, chatUUID: string, messageUUID: string) {
    queryClient.setQueryData<InfiniteData<GetMessagesResponse>>(
        queryKeys.messagesChat(chatUUID),
        (old) => {
            if (!old) return old;

            const exists = old.pages.some(p =>
                p.messages.some(m => m.uuid === messageUUID)
            );
            if (!exists) return old;

            return {
                ...old,
                pages: old.pages.map(page => ({
                    ...page,
                    messages: page.messages.filter(m => m.uuid !== messageUUID),
                })),
            };
        }
    );
}