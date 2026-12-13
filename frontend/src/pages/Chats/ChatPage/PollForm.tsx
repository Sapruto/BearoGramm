import type { PollExtraData } from '@/shared/api/messages';
import { Check, Plus, X } from 'lucide-react';
import { useLayoutEffect, useRef, useState } from 'react';

export type PollDraft = Omit<PollExtraData, 'extra_data_type'>;

type Props = {
    onSubmit: (poll: PollDraft) => void;
    isPending?: boolean;
};

type Answer = { id: string; text: string };

const MIN_ANSWERS = 2;
const MAX_ANSWERS = 10;

const FOCUS = 'focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3f3f46]';
const FIELD =
    'w-full rounded-lg border border-[#27272a] bg-[#1a1a1d] px-3 py-2 text-sm text-[#f4f4f5] placeholder:text-[#71717a] outline-none transition-colors focus:border-[#3f3f46]';

const newAnswer = (): Answer => ({ id: crypto.randomUUID(), text: '' });

type CheckProps = { checked: boolean; onChange: (v: boolean) => void; label: string };

const Checkbox = ({ checked, onChange, label }: CheckProps) => (
    <button
        type="button"
        role="checkbox"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`flex items-center gap-2 rounded-md text-sm text-[#d4d4d8] hover:text-[#f4f4f5] transition-colors cursor-pointer ${FOCUS}`}
    >
        <span
            className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-[4px] border transition-colors ${checked ? 'border-[#f4f4f5] bg-[#f4f4f5]' : 'border-[#52525b]'
                }`}
        >
            {checked && <Check size={12} strokeWidth={3} className="stroke-[#0a0a0b]" />}
        </span>
        {label}
    </button>
);

const PollForm = ({ onSubmit, isPending = false }: Props) => {
    const [question, setQuestion] = useState('');
    const [answers, setAnswers] = useState<Answer[]>(() => [newAnswer(), newAnswer()]);
    const [multi, setMulti] = useState(false);
    const [anonymous, setAnonymous] = useState(false);
    const questionRef = useRef<HTMLTextAreaElement>(null);

    useLayoutEffect(() => {
        const el = questionRef.current;
        if (!el) return;
        el.style.height = 'auto';
        el.style.height = `${el.scrollHeight}px`;
    }, [question]);

    const updateAnswer = (id: string, text: string) =>
        setAnswers((prev) => prev.map((a) => (a.id === id ? { ...a, text } : a)));

    const removeAnswer = (id: string) =>
        setAnswers((prev) => prev.filter((a) => a.id !== id));

    const addAnswer = () =>
        setAnswers((prev) => (prev.length >= MAX_ANSWERS ? prev : [...prev, newAnswer()]));

    const filled = answers.map((a) => a.text.trim()).filter(Boolean);
    const canPost = question.trim().length > 0 && filled.length >= MIN_ANSWERS && !isPending;
    const canRemove = answers.length > MIN_ANSWERS;

    const handleSubmit = () => {
        if (!canPost) return;
        onSubmit({ question: question.trim(), options: filled, multi, anonymous, votes: {} });
    };

    return (
        <div className="flex flex-col gap-4 px-6 pb-6">
            <div className="flex flex-col gap-1.5">
                <label htmlFor="poll-question" className="text-xs font-medium text-[#a1a1aa]">
                    Question
                </label>
                <textarea
                    id="poll-question"
                    ref={questionRef}
                    rows={1}
                    autoFocus
                    value={question}
                    maxLength={300}
                    placeholder="Ask a question"
                    onChange={(e) => setQuestion(e.target.value.replace(/\n/g, ' '))}
                    onKeyDown={(e) => {
                        if (e.key === 'Enter') e.preventDefault();
                    }}
                    className={`${FIELD} resize-none overflow-hidden wrap-break-word`}
                />
            </div>

            <div className="flex flex-col gap-1.5">
                <span className="text-xs font-medium text-[#a1a1aa]">Answers</span>

                <div className="flex flex-col gap-1.5">
                    {answers.map((a, i) => (
                        <div key={a.id} className="relative">
                            <input
                                type="text"
                                value={a.text}
                                maxLength={100}
                                placeholder={`Answer ${i + 1}`}
                                aria-label={`Answer ${i + 1}`}
                                onChange={(e) => updateAnswer(a.id, e.target.value)}
                                className={`${FIELD} ${canRemove ? 'pr-9' : ''}`}
                            />
                            {canRemove && (
                                <button
                                    type="button"
                                    aria-label={`Remove answer ${i + 1}`}
                                    onClick={() => removeAnswer(a.id)}
                                    className={`absolute right-1.5 top-1/2 flex h-6 w-6 -translate-y-1/2 items-center justify-center rounded-md text-[#71717a] hover:bg-red-500/10 hover:text-red-400 transition-colors cursor-pointer ${FOCUS}`}
                                >
                                    <X size={14} />
                                </button>
                            )}
                        </div>
                    ))}
                </div>

                {answers.length < MAX_ANSWERS && (
                    <button
                        type="button"
                        onClick={addAnswer}
                        className={`mt-0.5 flex items-center gap-1.5 self-start rounded-md px-1 py-0.5 text-sm text-[#a1a1aa] hover:text-[#f4f4f5] transition-colors cursor-pointer ${FOCUS}`}
                    >
                        <Plus size={14} />
                        Add answer
                    </button>
                )}
            </div>

            <div className="flex items-center gap-5">
                <Checkbox checked={multi} onChange={setMulti} label="Multiple answers" />
                <Checkbox checked={anonymous} onChange={setAnonymous} label="Anonymous" />
            </div>

            <button
                type="button"
                disabled={!canPost}
                onClick={handleSubmit}
                className={`w-full rounded-lg border border-[#3f3f46] bg-[#27272a] px-3.5 py-2 text-sm font-medium text-[#f4f4f5] transition-colors hover:bg-[#3f3f46] disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-[#27272a] cursor-pointer ${FOCUS}`}
            >
                {isPending ? 'Posting...' : 'Post'}
            </button>
        </div>
    );
};

export default PollForm;