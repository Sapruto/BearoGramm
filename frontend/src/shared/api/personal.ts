import { apiClient } from "./client";
import type { GetProfileResponse } from "./profile";

export type PersonalChat = {
    uuid: string;
    chat_type: 'personal';
    partner_uuid: string;
    partner_profile: GetProfileResponse;
    created_at: string;
    updated_at: string;
    last_message_at?: string;
    unread_count: number;
};

export type GetPersonalChatsParams = {
    limit: number;
    offset: number;
};

export type GetPersonalChatsResponse = {
    items: PersonalChat[];
    total: number;
    limit: number;
    offset: number;
};

export const getPersonalChats = async (params: GetPersonalChatsParams): Promise<GetPersonalChatsResponse> => {
    const res = await apiClient.get('/api/personal/', { params });
    return res.data;
};

export type CreatePersonalChatRequest = {
    other_user_phone: string;
};

export type CreatePersonalChatResponse = {
    uuid: string;
    chat_type: 'personal';
    partner_uuid: string;
    created_at: string;
    updated_at: string;
    partner_profile: GetProfileResponse;
};

export const addFriend = async (data: CreatePersonalChatRequest): Promise<CreatePersonalChatResponse> => {
    const res = await apiClient.post('/api/personal/create', data);
    return res.data;
};

export type GetChatPartnerResponse = {
    partner_uuid: string;
    partner_profile: GetProfileResponse;
};

export const getChatPartner = async (chatUUID: string): Promise<GetChatPartnerResponse> => {
    const res = await apiClient.get(`/api/personal/${chatUUID}/partner`);
    return res.data;
};

export type DeletePersonalChatResponse = {
    message: string;
    chat_uuid: string;
};

export const deletePersonalChat = async (chatUUID: string): Promise<DeletePersonalChatResponse> => {
    const res = await apiClient.delete('/api/personal/' + chatUUID);
    return res.data;
};