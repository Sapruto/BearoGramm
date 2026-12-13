import { createProfile } from '@/shared/api/auth';
import { useMutation } from '@tanstack/react-query';

export const useCreateProfile = () => {
    return useMutation({
        mutationFn: createProfile,
    });
};