
import { useGetProfileByUser } from '@/shared/hooks/profile/useGetProfileByUser';

type Props = {
    userUUID: string;
};

const VoterAvatar = ({ userUUID }: Props) => {
    const { data: profile, isLoading } = useGetProfileByUser(userUUID);

    if (isLoading || !profile) {
        return (
            <div className="h-5 w-5 rounded-full border border-[#111113] bg-[#27272a]" />
        );
    }

    return (
        <img
            src={profile.media.url}
            alt={profile.username}
            title={profile.username}
            className="h-5 w-5 rounded-full border border-[#111113] object-cover"
        />
    );
};

export default VoterAvatar;
