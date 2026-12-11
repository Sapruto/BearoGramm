import type { VoteResponse } from '@/shared/api/extraData/poll';
import type { PollExtraData } from '@/shared/api/messages';
import { useVote } from '@/shared/hooks/extraData/poll/useVote';
import { useAuthStore } from '@/store/authStore';
import { Check, EyeOff } from 'lucide-react';
import { useState } from 'react';

type Props = {
    poll: PollExtraData;
    messageUUID: string;
};

const FOCUS = 'focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3f3f46]';

const PollRenderer = ({ poll, messageUUID }: Props) => {
    const { question, options, multi, anonymous } = poll;
    const [selected, setSelected] = useState<number[]>([]);
    const [voted, setVoted] = useState(false);
    const { mutate: vote, isPending } = useVote();

    const toggle = (index: number) => {
        if (voted) return;

        setSelected((prev) => {
            if (!multi) return [index];
            return prev.includes(index)
                ? prev.filter((i) => i !== index)
                : [...prev, index];
        });
    };

    const handleVote = () => {
        if (selected.length === 0 || voted) return;

        vote(
            { message_uuid: messageUUID, option_indexes: selected },
            {
                onSuccess: (data: VoteResponse) => {
                    setVoted(true);
                }
            }
        )
    };

    return (
        <div className="w-full min-w-60 max-w-[320px] rounded-[14px] border border-[#1f1f23] bg-[#0f0f11] shadow-[0_12px_32px_rgba(0,0,0,0.35)]">
            <div className="flex items-start gap-3 px-4 pt-4 pb-3">
                <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-medium text-[#f4f4f5] wrap-break-word">{question}</h3>
                    <div className="mt-1 flex items-center gap-1.5 text-xs text-[#a1a1aa]">
                        <span>{multi ? 'Multiple answers' : 'Single answer'}</span>
                        <span className="text-[#52525b]">·</span>
                        <span className="flex items-center gap-1">
                            {anonymous && <EyeOff size={12} />}
                            {anonymous ? 'Anonymous' : 'Public'}
                        </span>
                    </div>
                </div>
            </div>

            <div
                role={multi ? 'group' : 'radiogroup'}
                aria-label={question}
                className="flex flex-col gap-1.5 px-4 pb-3"
            >
                {options.map((option, index) => {
                    const isSelected = selected.includes(index);

                    return (
                        <button
                            key={index}
                            type="button"
                            role={multi ? 'checkbox' : 'radio'}
                            aria-checked={isSelected}
                            disabled={voted}
                            onClick={() => toggle(index)}
                            className={[
                                'flex w-full items-center gap-2.5 rounded-lg border px-3 py-2 text-left text-sm transition-colors',
                                'disabled:cursor-not-allowed disabled:opacity-60',
                                FOCUS,
                                isSelected
                                    ? 'border-[#3f3f46] bg-[#27272a] text-[#f4f4f5]'
                                    : 'border-transparent bg-[#1a1a1d] text-[#d4d4d8] hover:bg-[#27272a] hover:text-[#f4f4f5]',
                            ].join(' ')}
                        >
                            <span
                                className={[
                                    'flex h-4 w-4 shrink-0 items-center justify-center border transition-colors',
                                    multi ? 'rounded-[4px]' : 'rounded-full',
                                    isSelected
                                        ? 'border-[#f4f4f5] bg-[#f4f4f5]'
                                        : 'border-[#52525b]',
                                ].join(' ')}
                            >
                                {isSelected &&
                                    (multi ? (
                                        <Check size={12} className="stroke-[#0a0a0b]" strokeWidth={3} />
                                    ) : (
                                        <span className="h-1.5 w-1.5 rounded-full bg-[#0a0a0b]" />
                                    ))}
                            </span>
                            <span className="min-w-0 wrap-break-word">{option}</span>
                        </button>
                    );
                })}
            </div>

            <div className="px-4 pb-4">
                {voted ? (
                    <div className="flex items-center justify-center gap-1.5 rounded-lg bg-[#1a1a1d] py-2 text-xs text-[#a1a1aa]">
                        <Check size={13} />
                        Your vote has been counted
                    </div>
                ) : (
                    <button
                        type="button"
                        onClick={handleVote}
                        disabled={selected.length === 0 || isPending}
                        className={`w-full rounded-lg border border-[#3f3f46] bg-[#27272a] px-3.5 py-2 text-sm font-medium text-[#f4f4f5] transition-colors hover:bg-[#3f3f46] disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-[#27272a] ${FOCUS}`}
                    >
                        Vote
                    </button>
                )}
            </div>
        </div>
    );
};

export default PollRenderer;