import { apiClient } from "./client";
import type { Gender } from "./profile";

export type PhoneAuthCreator = {
    auth_type: 'phone';
    phone_number: string;
    credential: string;
}

export type EmailAuthCreator = {
    auth_type: 'email';
    email: string;
    credential: string;
}

export type AuthCreator = | PhoneAuthCreator | EmailAuthCreator;

export type SendCodeRequest = {
    creator: AuthCreator;
};

export const sendVerifyCode = async (data: SendCodeRequest) => {
    const res = await apiClient.post('/api/auth/send_verify_code', data);
    return res.data;
};

export type UserEntity = {
    uuid: string,
    phone_number: string,
    created_at: string,
    updated_at: string,
};

export type UserDTO = {
    token: string;
    user: UserEntity;
}

export type VerifyCodeRequest = {
    creator: AuthCreator;
};

export type VerifyCodeResponse =
    | {
        requires_profile_setup: true;
        user_dto?: UserDTO;
        token_to_profile_setup: string;
    }
    | {
        requires_profile_setup: false;
        user_dto: UserDTO;
        token_to_profile_setup: string;
    };

export const verifyCode = async (data: VerifyCodeRequest): Promise<VerifyCodeResponse> => {
    const res = await apiClient.post('/api/auth/verify_phone', data);
    return res.data;
};

export type CreateProfileRequest = {
    token: string;
    username: string;
    name: string;
    banner_color?: string | null;
    gender?: Gender | null;
    bio?: string | null;
    avatar_media?: File | null;
};

export const createProfile = async (data: CreateProfileRequest): Promise<UserDTO> => {
    const formData = new FormData();

    formData.append('token', data.token);
    formData.append('username', data.username);
    formData.append('name', data.name);

    if (data.banner_color != null) {
        formData.append('banner_color', data.banner_color);
    }

    if (data.gender != null) {
        formData.append('gender', data.gender);
    }

    if (data.bio != null) {
        formData.append('bio', data.bio);
    }

    if (data.avatar_media != null) {
        formData.append('avatar_media', data.avatar_media);
    }

    const response = await apiClient.post<UserDTO>(
        '/api/auth/create_profile',
        formData
    );

    return response.data;
};