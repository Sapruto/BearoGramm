import { apiClient } from "./client";

export type MediaDTO = {
    uuid: string;
    filename: string;
    url: string;
    content_type: string | null;
    size: number;
    uploaded_at: string;
    castrated_url: string;
};

import type { AxiosRequestConfig } from 'axios';

type FormValue = string | number | boolean | Blob | null | undefined;

export const toFormData = (data: Record<string, FormValue>): FormData => {
    const formData = new FormData();
    Object.entries(data).forEach(([key, value]) => {
        if (value === undefined || value === null) return;
        formData.append(key, value instanceof Blob ? value : String(value));
    });
    return formData;
};

export const createMultipartRequest = <TData extends Record<string, FormValue>, TResponse>(
    url: string,
    method: 'post' | 'patch' | 'put' = 'post',
    config?: AxiosRequestConfig,
) => async (data: TData): Promise<TResponse> => {
    const res = await apiClient.request<TResponse>({
        ...config,
        url,
        method,
        data: toFormData(data),
    });
    return res.data;
};