import { useMutation } from '@tanstack/react-query';
import { updateMessage } from '../../api/messages';

export const useUpdateMessage = () => {
    return useMutation({
        mutationFn: updateMessage,
    });
};