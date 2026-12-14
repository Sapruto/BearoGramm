
import { Dialog } from '@mui/material';
import { X, Users, Check } from 'lucide-react';
import { useGetProfileByUser } from '@/shared/hooks/profile/useGetProfileByUser';
import VoterAvatar from './VoterAvatar';

type PollResult = {
    optionIndex: number;
    count: number;
    voters: string[];
};

interface VotersModalProps {
    open: boolean;
    options: string[];
    results: PollResult[];
    onClose: () => void;
}

export function VotersModal({
    open,
    options,
    results,
    onClose,
}: VotersModalProps) {
    return (
        <Dialog
            open={open}
            onClose={onClose}
            slotProps={{
                backdrop: {
                    sx: {
                        backgroundColor: 'rgba(0, 0, 0, 0.75)',
                    },
                },
                paper: {
                    sx: {
                        bgcolor: '#0f0f11',
                        backgroundImage: 'none',
                        color: '#f4f4f5',
                        borderRadius: '14px',
                        border: '1px solid #1f1f23',
                        boxShadow: '0 24px 60px rgba(0, 0, 0, 0.6)',
                        maxWidth: 440,
                        width: '100%',
                        maxHeight: '80vh',
                        m: 2,
                    },
                },
            }}
        >
            <div className="flex items-center justify-between border-b border-[#1f1f23] px-5 py-4">
                <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-full border border-[#27272a] bg-[#1a1a1d]">
                        <Users size={16} className="text-[#d4d4d8]" />
                    </div>

                    <div>
                        <h2 className="text-sm font-medium text-[#f4f4f5]">
                            Poll voters
                        </h2>
                        <p className="mt-0.5 text-xs text-[#71717a]">
                            {results.reduce(
                                (sum, result) => sum + result.count,
                                0
                            )}{' '}
                            total votes
                        </p>
                    </div>
                </div>

                <button
                    type="button"
                    onClick={onClose}
                    className="flex h-8 w-8 items-center justify-center rounded-lg text-[#71717a] transition-colors hover:bg-[#1a1a1d] hover:text-[#f4f4f5] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3f3f46]"
                >
                    <X size={16} />
                </button>
            </div>

            <div className="max-h-[65vh] overflow-y-auto px-5 py-4">
                <div className="flex flex-col gap-5">
                    {results.map((result) => (
                        <section key={result.optionIndex}>
                            <div className="mb-3 flex items-center justify-between gap-3">
                                <h3 className="min-w-0 text-sm font-medium text-[#e4e4e7] wrap-break-word">
                                    {options[result.optionIndex]}
                                </h3>

                                <span className="shrink-0 rounded-md border border-[#27272a] bg-[#1a1a1d] px-2 py-1 text-xs text-[#a1a1aa]">
                                    {result.count}{' '}
                                    {result.count === 1 ? 'vote' : 'votes'}
                                </span>
                            </div>

                            {result.voters.length === 0 ? (
                                <div className="rounded-lg border border-[#1f1f23] bg-[#1a1a1d] px-3 py-3 text-xs text-[#71717a]">
                                    No votes yet
                                </div>
                            ) : (
                                <div className="flex flex-col gap-1">
                                    {result.voters.map((uuid) => (
                                        <VoterRow
                                            key={uuid}
                                            userUUID={uuid}
                                        />
                                    ))}
                                </div>
                            )}
                        </section>
                    ))}
                </div>
            </div>

            <div className="border-t border-[#1f1f23] px-5 py-3">
                <button
                    type="button"
                    onClick={onClose}
                    className="w-full rounded-lg border border-[#27272a] bg-[#1a1a1d] px-3.5 py-2 text-sm text-[#d4d4d8] transition-colors hover:bg-[#27272a] hover:text-[#f4f4f5] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3f3f46]"
                >
                    Close
                </button>
            </div>
        </Dialog>
    );
}

interface VoterRowProps {
    userUUID: string;
}

function VoterRow({ userUUID }: VoterRowProps) {
    const { data: profile, isLoading } =
        useGetProfileByUser(userUUID);

    return (
        <div className="flex items-center gap-3 rounded-lg px-2.5 py-2 transition-colors hover:bg-[#1a1a1d]">
            <VoterAvatar userUUID={userUUID} />

            <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-[#e4e4e7]">
                    {isLoading
                        ? 'Loading profile...'
                        : profile?.username ?? 'Unknown user'}
                </p>

                <p className="truncate text-xs text-[#71717a]">
                    {userUUID}
                </p>
            </div>

            <Check
                size={14}
                className="shrink-0 text-[#52525b]"
            />
        </div>
    );
}

export default VotersModal;
