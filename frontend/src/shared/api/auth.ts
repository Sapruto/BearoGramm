import { apiClient } from "./client";

export type SendCodeRequest = {
    phone_number: string;
};

export type SendCodeResponse = {
    success: boolean;
};

export const sendCode = async (data: SendCodeRequest): Promise<SendCodeResponse> => {
    const res = await apiClient.post('/api/auth/send_verify_code', data);
    return res.data;
};

export type UserEntity = {
    uuid: string,
    phone_number: string,
    created_at: string,
    updated_at: string,
};

export type VerifyCodeRequest = {
    phone_number: string;
    code: string;
};

export type VerifyCodeResponse =
    | {
        requires_profile_setup: true;
        token?: string;
        user?: UserEntity;
        just_created: boolean;
    }
    | {
        requires_profile_setup: false;
        token: string;
        user: UserEntity;
        just_created: boolean;
    };

export const verifyCode = async (data: VerifyCodeRequest): Promise<VerifyCodeResponse> => {
    const res = await apiClient.post('/api/auth/verify_phone', data);
    return res.data;
};

export type CreateProfileRequest = {
    phone_number: string;
    code: string;
    username: string;
}

export const createProfile = async (data: CreateProfileRequest): Promise<VerifyCodeResponse> => {
    const res = await apiClient.post('/api/auth/create_profile', data);
    return res.data;
}