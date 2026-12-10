import type { InfiniteData, QueryClient } from "@tanstack/react-query";
import { queryKeys } from "../queryKeys";
import type { GetMessagesResponse, MessageEntity } from "@/shared/api/messages";

export function updateMessageInCache(queryClient: QueryClient, chatUUID: string, message: MessageEntity) {
    queryClient.setQueryData<InfiniteData<GetMessagesResponse>>(
        queryKeys.messagesChat(chatUUID),
        (old) => {
            if (!old) return old;

            const exists = old.pages.some(p =>
                p.messages.some(m => m.uuid === message.uuid)
            );
            if (!exists) return old;

            return {
                ...old,
                pages: old.pages.map(page => ({
                    ...page,
                    messages: page.messages.map(m =>
                        m.uuid === message.uuid ? message : m
                    ),
                })),
            };
        }
    );
}