import { useTypingStore } from '@/store/typingStore';
import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { useAuthStore } from '../../store/authStore';
import { chatSocket } from '../api/wsClient';
import { messageNotify, playNotifySound } from '../lib/messageNotify';
import { queryKeys } from '../lib/queryKeys';
import { useRemovePersonalChat } from '../lib/useRemovePersonalChat';
import { updatePersonalChatLastMessageAt } from '../lib/updatePersonalChatLastMessageAt';
import { addMessageToCache } from '../lib/messageCache/addMessageToCache';
import { removeMessageFromCache } from '../lib/messageCache/removeMessageFromCache';
import { updateMessageInCache } from '../lib/messageCache/editMessageInCache';

export function ChatSocketProvider({ children }: { children: React.ReactNode }) {
    const queryClient = useQueryClient();
    const token = useAuthStore((state) => state.token);
    const userUUID = useAuthStore((state) => state.userUUID);
    const { uuid: chatUUID } = useParams();

    const chatUUIDRef = useRef(chatUUID);
    chatUUIDRef.current = chatUUID;

    const removePersonalChat = useRemovePersonalChat();

    useEffect(() => {
        if (Notification.permission === 'default') {
            Notification.requestPermission();
        }
    }, []);

    useEffect(() => {
        if (!token) return;

        chatSocket.connect();

        const { add: addTypingIndicator, remove: removeTypingIndicator, clear: clearTypingIndicator } = useTypingStore.getState();

        const unsubscribe = chatSocket.subscribe((msg) => {
            switch (msg.type) {
                case 'message_created':
                    messageNotify(chatUUIDRef.current, msg.data);
                    addMessageToCache(queryClient, msg.data.chat_uuid, msg.data);
                    updatePersonalChatLastMessageAt(queryClient, msg.data.chat_uuid, msg.data.created_at);
                    removeTypingIndicator(msg.data.chat_uuid, msg.data.user_uuid);

                    if (chatUUIDRef.current === msg.data.chat_uuid && msg.data.user_uuid !== userUUID) {
                        chatSocket.send({
                            type: "last_read_message", data: {
                                user_uuid: userUUID,
                                chat_uuid: chatUUIDRef.current
                            }
                        });
                    }
                    break;
                case 'message_updated':
                case 'extra_data_update':
                    updateMessageInCache(queryClient, msg.data.chat_uuid, msg.data);
                    break;
                case 'message_deleted':
                    removeMessageFromCache(queryClient, msg.data.chat_uuid, msg.data.message_uuid);
                    // TODO: updatePersonalChatLastMessageAt
                    break;
                case 'chat_created':
                    queryClient.invalidateQueries({ queryKey: queryKeys.personalChats });
                    break;
                case 'chat_deleted':
                    removePersonalChat(msg.data.chat_uuid);
                    break;
                case 'typing':
                    addTypingIndicator(msg.data.chat_uuid, msg.data.user_uuid);
                    break;
                case 'friends:new_request':
                    playNotifySound();
                    queryClient.invalidateQueries({ queryKey: queryKeys.friendsAll });
                    break;
                case 'friends:changed_status':
                    queryClient.invalidateQueries({ queryKey: queryKeys.friendsAll });
                    break;
            }
        });

        return () => {
            unsubscribe();
            chatSocket.disconnect();
            clearTypingIndicator();
        };
    }, [token, queryClient, removePersonalChat, userUUID]);

    return <>{children}</>;
}