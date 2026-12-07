import Skeleton from "@mui/material/Skeleton";

type Props = {
    nameWidth: number;
};

const skeletonSx = { bgcolor: 'rgba(255, 255, 255, 0.06)' };

export const ChatListItemSkeleton = ({ nameWidth }: Props) => (
    <div className="flex items-center gap-2.5 px-2 py-2 min-w-0">
        <Skeleton variant="circular" width={36} height={36} sx={skeletonSx} className="shrink-0" />
        <Skeleton
            variant="rounded"
            width={nameWidth}
            height={14}
            sx={{ ...skeletonSx, borderRadius: '6px' }}
        />
    </div>
);