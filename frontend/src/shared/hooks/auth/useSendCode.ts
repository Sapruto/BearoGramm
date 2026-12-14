import { sendVerifyCode } from '@/shared/api/auth';
import { useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';

export const useSendVerifyCode = () => {
    return useMutation({
        mutationFn: sendVerifyCode,
        onError: () => {
            toast.error("Couldn't send the code!");
            return;
        }
    });
};