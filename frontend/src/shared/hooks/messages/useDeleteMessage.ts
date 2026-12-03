import { useMutation } from '@tanstack/react-query';
import { deleteMessage } from '../../api/messages';

export const useDeleteMessage = () => {
    return useMutation({
        mutationFn: (messageUUID: string) => deleteMessage(messageUUID),
    });
};