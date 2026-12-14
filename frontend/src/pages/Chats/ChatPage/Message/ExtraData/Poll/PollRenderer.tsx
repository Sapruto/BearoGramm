
import type { PollExtraData } from '@/shared/api/messages';
import { useVote } from '@/shared/hooks/extraData/poll/useVote';
import {
    Check,
    EyeOff,
    BarChart3,
    Users,
    X,
} from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import VoterAvatar from './VoterAvatar';
import VotersModal from './VotersModal';
import { useAuthStore } from '@/store/authStore';

type Props = {
    poll: PollExtraData;
    messageUUID: string;
};

type PollMode = 'vote' | 'results';

const FOCUS =
    'focus:outline-none focus-visible:ring-2 focus-visible:ring-[#52525b]';

const PollRenderer = ({ poll, messageUUID }: Props) => {
    const { userUUID } = useAuthStore();

    const { question, options, multi, anonymous } = poll;

    const initialVote = poll.votes[userUUID!] ?? [];
    const hasVoted = initialVote.length > 0;

    const [selected, setSelected] = useState<number[]>(initialVote);
    const [myVote, setMyVote] = useState<number[]>(initialVote);
    const [mode, setMode] = useState<PollMode>(
        hasVoted ? 'results' : 'vote'
    );
    const [showVoters, setShowVoters] = useState(false);

    const { mutate: vote, isPending } = useVote();

    const [votes, setVotes] = useState(poll.votes);

    useEffect(() => {
        setVotes(poll.votes);

        const userVote = poll.votes[userUUID!] ?? [];

        setMyVote(userVote);
        setSelected(userVote);
        setMode(userVote.length > 0 ? 'results' : 'vote');
    }, [poll.votes, userUUID]);

    const currentHasVoted = myVote.length > 0;

    const hasChanges =
        selected.length !== myVote.length ||
        !selected.every((index) => myVote.includes(index));

    const results = useMemo(() => {
        return options.map((_, optionIndex) => {
            const voters = Object.entries(votes)
                .filter(([, indexes]) => indexes.includes(optionIndex))
                .map(([uuid]) => uuid);

            return {
                optionIndex,
                count: voters.length,
                voters,
            };
        });
    }, [options, votes]);

    const totalVoters = Object.values(votes).filter(
        (indexes) => indexes.length > 0
    ).length;

    const maxVotes = Math.max(...results.map((result) => result.count), 0);

    const handleToggle = (index: number) => {
        if (isPending) return;

        setSelected((prev) => {
            if (!multi) {
                return prev.includes(index) ? [] : [index];
            }

            return prev.includes(index)
                ? prev.filter((i) => i !== index)
                : [...prev, index];
        });
    };

    const handleVote = () => {
        if (isPending || !hasChanges) return;

        const newVote = [...selected];

        vote(
            {
                message_uuid: messageUUID,
                option_indexes: newVote,
            },
            {
                onSuccess: () => {
                    setMyVote(newVote);

                    setVotes((prev) => ({
                        ...prev,
                        ...(newVote.length > 0
                            ? { [userUUID!]: newVote }
                            : Object.fromEntries(
                                Object.entries(prev).filter(
                                    ([uuid]) => uuid !== userUUID
                                )
                            )),
                    }));

                    setMode('results');
                },
            }
        );
    };

    const handleRemoveVote = () => {
        if (isPending || !currentHasVoted) return;

        vote(
            {
                message_uuid: messageUUID,
                option_indexes: [],
            },
            {
                onSuccess: () => {
                    setSelected([]);
                    setMyVote([]);

                    setVotes((prev) => {
                        const next = { ...prev };
                        delete next[userUUID!];
                        return next;
                    });

                    setMode('vote');
                },
            }
        );
    };

    return (
        <div className="w-full min-w-60 max-w-85 overflow-hidden rounded-[14px] border border-[#27272a] bg-[#111113] shadow-[0_8px_24px_rgba(0,0,0,0.25)]">
            <div className="flex items-start gap-3 px-4 pt-4 pb-3">
                <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-semibold text-[#f4f4f5] wrap-break-word">
                        {question}
                    </h3>

                    <div className="mt-1.5 flex items-center gap-1.5 text-xs text-[#71717a]">
                        {multi ? 'Multiple answers' : 'Single answer'}
                        <span>·</span>
                        {anonymous && <EyeOff size={12} />}
                        {anonymous ? 'Anonymous' : 'Public'}
                    </div>
                </div>

                <div className="flex items-center gap-1 text-xs text-[#a1a1aa]">
                    <Users size={13} />
                    {totalVoters}
                </div>
            </div>

            <div className="mx-4 mb-3 flex rounded-lg bg-[#1a1a1d] p-1">
                <button
                    type="button"
                    onClick={() => setMode('vote')}
                    className={[
                        'flex-1 rounded-md py-1.5 text-xs font-medium transition-colors',
                        FOCUS,
                        mode === 'vote'
                            ? 'bg-[#333336] text-[#f4f4f5]'
                            : 'text-[#71717a] hover:text-[#d4d4d8]',
                    ].join(' ')}
                >
                    Vote
                </button>

                <button
                    type="button"
                    onClick={() => setMode('results')}
                    className={[
                        'flex-1 rounded-md py-1.5 text-xs font-medium transition-colors',
                        FOCUS,
                        mode === 'results'
                            ? 'bg-[#333336] text-[#f4f4f5]'
                            : 'text-[#71717a] hover:text-[#d4d4d8]',
                    ].join(' ')}
                >
                    <span className="flex items-center justify-center gap-1.5">
                        <BarChart3 size={13} />
                        Results
                    </span>
                </button>
            </div>

            {mode === 'vote' && (
                <div className="flex flex-col gap-1.5 px-4 pb-3">
                    {options.map((option, index) => {
                        const isSelected = selected.includes(index);

                        return (
                            <button
                                key={index}
                                type="button"
                                role={multi ? 'checkbox' : 'radio'}
                                aria-checked={isSelected}
                                disabled={isPending}
                                onClick={() => handleToggle(index)}
                                className={[
                                    'flex w-full items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm transition-colors',
                                    FOCUS,
                                    isSelected
                                        ? 'border-[#52525b] bg-[#27272a] text-[#f4f4f5]'
                                        : 'border-transparent bg-[#1a1a1d] text-[#d4d4d8] hover:bg-[#27272a]',
                                ].join(' ')}
                            >
                                <span
                                    className={[
                                        'flex h-4 w-4 shrink-0 items-center justify-center border',
                                        multi ? 'rounded-[4px]' : 'rounded-full',
                                        isSelected
                                            ? 'border-[#f4f4f5] bg-[#f4f4f5]'
                                            : 'border-[#52525b]',
                                    ].join(' ')}
                                >
                                    {isSelected &&
                                        (multi ? (
                                            <Check
                                                size={12}
                                                className="stroke-[#111113]"
                                                strokeWidth={3}
                                            />
                                        ) : (
                                            <span className="h-1.5 w-1.5 rounded-full bg-[#111113]" />
                                        ))}
                                </span>

                                <span className="min-w-0 flex-1 wrap-break-word">
                                    {option}
                                </span>
                            </button>
                        );
                    })}
                </div>
            )}

            {mode === 'results' && (
                <div className="flex flex-col gap-3 px-4 pb-3">
                    {results.map((result) => {
                        const percentage =
                            totalVoters > 0
                                ? Math.round(
                                    (result.count / totalVoters) * 100
                                )
                                : 0;

                        const isWinner =
                            result.count === maxVotes && maxVotes > 0;

                        const hasMyVote = myVote.includes(
                            result.optionIndex
                        );

                        return (
                            <div
                                key={result.optionIndex}
                                className="flex flex-col gap-1.5"
                            >
                                <div className="flex items-center gap-2">
                                    <span className="min-w-0 flex-1 text-sm text-[#e4e4e7] wrap-break-word">
                                        {options[result.optionIndex]}
                                    </span>

                                    {hasMyVote && (
                                        <span className="text-[10px] text-[#a1a1aa]">
                                            Your vote
                                        </span>
                                    )}

                                    {isWinner && (
                                        <Check
                                            size={13}
                                            className="shrink-0 text-[#f4f4f5]"
                                        />
                                    )}
                                </div>

                                <div className="h-1.5 overflow-hidden rounded-full bg-[#27272a]">
                                    <div
                                        className={[
                                            'h-full rounded-full transition-all duration-500',
                                            isWinner
                                                ? 'bg-[#d4d4d8]'
                                                : 'bg-[#52525b]'
                                        ].join(' ')}
                                        style={{
                                            width: `${percentage}%`,
                                        }}
                                    />
                                </div>

                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-1.5">
                                        <span className="text-xs text-[#a1a1aa]">
                                            {result.count}{' '}
                                            {result.count === 1
                                                ? 'vote'
                                                : 'votes'}
                                        </span>

                                        {!anonymous &&
                                            result.voters.length > 0 && (
                                                <div className="ml-1 flex items-center">
                                                    {result.voters
                                                        .slice(0, 3)
                                                        .map((uuid) => (
                                                            <VoterAvatar
                                                                key={uuid}
                                                                userUUID={uuid}
                                                            />
                                                        ))}

                                                    {result.voters.length >
                                                        3 && (
                                                            <span className="ml-1 text-[10px] text-[#71717a]">
                                                                +
                                                                {result.voters
                                                                    .length - 3}
                                                            </span>
                                                        )}
                                                </div>
                                            )}
                                    </div>

                                    <span className="text-xs font-medium text-[#a1a1aa]">
                                        {percentage}%
                                    </span>
                                </div>
                            </div>
                        );
                    })}

                    {!anonymous && totalVoters > 0 && (
                        <button
                            type="button"
                            onClick={() => setShowVoters(true)}
                            className={`mt-1 flex items-center justify-center gap-1.5 rounded-lg bg-[#1a1a1d] py-2 text-xs text-[#a1a1aa] transition-colors hover:bg-[#27272a] hover:text-[#f4f4f5] ${FOCUS}`}
                        >
                            <Users size={13} />
                            View all voters
                        </button>
                    )}
                </div>
            )}

            <div className="border-t border-[#27272a] px-4 py-3">
                {mode === 'vote' && (
                    <button
                        type="button"
                        onClick={handleVote}
                        disabled={!hasChanges || isPending}
                        className={`w-full rounded-lg bg-[#e4e4e7] px-3 py-2 text-sm font-medium text-[#111113] transition-colors hover:bg-white disabled:cursor-not-allowed disabled:opacity-40 ${FOCUS}`}
                    >
                        {isPending
                            ? 'Processing...'
                            : currentHasVoted
                                ? 'Update vote'
                                : 'Vote'}
                    </button>
                )}

                {mode === 'results' && currentHasVoted && (
                    <button
                        type="button"
                        onClick={handleRemoveVote}
                        disabled={isPending}
                        className={`flex w-full items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs text-[#71717a] transition-colors hover:text-[#f4f4f5] disabled:opacity-50 ${FOCUS}`}
                    >
                        <X size={13} />
                        Remove my vote
                    </button>
                )}

                {mode === 'results' && !currentHasVoted && (
                    <button
                        type="button"
                        onClick={() => setMode('vote')}
                        className={`w-full rounded-lg bg-[#27272a] py-2 text-xs font-medium text-[#e4e4e7] transition-colors hover:bg-[#3f3f46] ${FOCUS}`}
                    >
                        Vote now
                    </button>
                )}
            </div>

            <VotersModal
                open={showVoters}
                options={options}
                results={results}
                onClose={() => setShowVoters(false)}
            />
        </div>
    );
};

export default PollRenderer;
