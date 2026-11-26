import { apiClient } from "./client";
import { createMultipartRequest, type MediaDTO } from "./media";

export type Gender = 'bear' | 'male' | 'female' | 'ameba' | 'troll_face' | 'communist' | 'cock' | 'imperialist';

export type Profile = {
    uuid: string;
    name: string;
    banner_color: string;
    gender: Gender;
    bio: string;
    updated_at?: string;
    user_uuid: string;
};

export type GetProfileResponse = {
    profile: Profile;
    media: MediaDTO;
    username?: string;
};

export const getMyProfile = async (): Promise<GetProfileResponse> => {
    const res = await apiClient.get('/api/profile/me');
    return res.data;
};

export type UpdateProfileRequest = {
    name?: string;
    avatar_media?: File;
    banner_color?: string;
    gender?: string;
    bio?: string;

    email?: string;
    username?: string;
};

export type UpdateProfileResponse = {
    success: boolean;
    message: string;
    profile: GetProfileResponse;
};

export const updateProfile = createMultipartRequest<UpdateProfileRequest, UpdateProfileResponse>(
    '/api/profile/me',
    'patch',
);

export const getProfileByUser = async (userUUID: string): Promise<GetProfileResponse> => {
    const res = await apiClient.get(`/api/profile/user/${userUUID}`);
    return res.data;
};