import { apiClient } from "./client";
import type { MediaDTO } from "./media";

export type MessageEntity = {
    uuid: string;
    message_text: string;

    created_at: string;
    updated_at?: string;

    is_stated: boolean;
    has_extra_data: boolean;

    chat_uuid: string;
    user_uuid: string;

    extra_data?: MessageDataEntity;
    references: MessageReferenceEntity[];
}

export type GetMessagesParams = {
    chat_uuid: string;
    limit: number;
    offset: number,
    show_new: boolean
};

export type GetMessagesResponse = {
    success: boolean;
    messages: MessageEntity[];
};

export const getMessages = async (params: GetMessagesParams, chatUUID: string): Promise<GetMessagesResponse> => {
    const res = await apiClient.get('/api/messages/get/' + chatUUID, { params });
    return res.data;
};

export type SendMessageRequest = {
    chat_uuid: string;
    message_text?: string;
    extra_data?: MessageDataEntity;
    references: MessageReferenceEntity[];
    files?: File[];
};

export type PollExtraData = {
    extra_data_type: 'poll';
    question: string;
    options: string[];
    multi: boolean;
    anonymous: boolean;
    votes: Record<string, number[]>
};

export type InlineKeyboardExtraData = {
    extra_data_type: 'inline_keyboard';
    rows: any[][];
};

export type EmbedExtraData = {
    extra_data_type: 'embed';
    url: string;
    title?: string;
    description?: string;
    image?: string;
};

export type MediaExtraData = {
    extra_data_type: 'media';
    media_uuids: string[];
    caption?: string;
    media: MediaDTO[];
};

type MessageDataBase = {
    message_uuid: string;
};

export type MessageDataEntity =
    | (MessageDataBase & { extra_data_type: 'poll'; payload: PollExtraData })
    | (MessageDataBase & { extra_data_type: 'inline_keyboard'; payload: InlineKeyboardExtraData })
    | (MessageDataBase & { extra_data_type: 'embed'; payload: EmbedExtraData })
    | (MessageDataBase & { extra_data_type: 'media'; payload: MediaExtraData });

export type MessageReferenceEntity = {
    uuid: string;
    reference_type: 'answer' | 'remember' | 'quote';
    source_uuid: string;
    target_uuid: string;
    span_start?: number;
    span_end?: number;
    span_all?: boolean;
    created_at: string;
};

export type SendMessageResponse = {
    success: boolean;
    message_text: string;
    extra_data?: MessageDataEntity;
    references: MessageReferenceEntity[];
};

export const sendMessage = async (data: SendMessageRequest): Promise<SendMessageResponse> => {
    const form = new FormData();

    form.append('chat_uuid', data.chat_uuid);
    if (data.message_text) form.append('message_text', data.message_text);

    if (data.extra_data) form.append('extra_data', JSON.stringify(data.extra_data));
    form.append('references', JSON.stringify(data.references ?? []));

    data.files?.forEach((file) => form.append('files', file));

    const res = await apiClient.post('/api/messages/send', form);
    return res.data;
};

export type DeleteMessageResponse = {
    success: boolean;
};

export const deleteMessage = async (messageUUID: string): Promise<DeleteMessageResponse> => {
    const res = await apiClient.delete('/api/messages/' + messageUUID);
    return res.data;
};

export type UpdateMessageRequest = {
    message_uuid: string;
    message_text?: string;
    extra_data?: MessageDataEntity;
    clear_extra_data?: boolean;
    to_add_files?: File[];
    to_remove_file_uuids?: string[];
};

export type UpdateMessageResponse = {
    success: boolean;
    message_entity?: MessageEntity;
};

export const updateMessage = async (data: UpdateMessageRequest): Promise<UpdateMessageResponse> => {
    const form = new FormData();

    if (data.message_text !== undefined) form.append('message_text', data.message_text);

    if (data.extra_data) form.append('extra_data', JSON.stringify(data.extra_data));
    form.append('clear_extra_data', String(data.clear_extra_data ?? false));

    if (data.to_remove_file_uuids?.length) {
        form.append('to_remove_file_uuids', JSON.stringify(data.to_remove_file_uuids));
    }

    data.to_add_files?.forEach((file) => form.append('to_add_files', file));

    const res = await apiClient.put('/api/messages/' + data.message_uuid, form);
    return res.data;
};