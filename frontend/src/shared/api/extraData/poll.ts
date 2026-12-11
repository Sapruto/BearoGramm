import { apiClient } from "../client";

export type VoteRequest = {
    message_uuid: string;
    option_indexes: number[];
};

export type VoteResponse = {
    results: number[];
    total_voters: number;
    my_vote: number[];
};

export const vote = async ({ message_uuid, ...data }: VoteRequest): Promise<VoteResponse> => {
    const res = await apiClient.post(`/api/messages/poll/vote/${message_uuid}`, data);
    return res.data;
};