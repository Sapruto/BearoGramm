import { vote } from '@/shared/api/extraData/poll';
import { useMutation } from '@tanstack/react-query';

export const useVote = () => {
    return useMutation({
        mutationFn: vote
    });
};