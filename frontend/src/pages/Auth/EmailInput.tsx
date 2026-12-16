import { AlertCircle, Mail } from 'lucide-react';
import { forwardRef, useImperativeHandle, useState } from 'react';

type Props = {
    value: string;
    onChange: (value: string) => void;
    error?: string | null;
    onValidate?: (isValid: boolean) => void;
    verifyOnBlur?: boolean;
};

export type EmailInputRef = {
    validate: () => boolean;
};

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

const EmailInput = forwardRef<EmailInputRef, Props>(
    ({ value, onChange, error, onValidate, verifyOnBlur = true }, ref) => {
        const [localError, setLocalError] = useState<string | null>(null);

        const validate = (val: string, blur: boolean = false): boolean => {
            const setError = (msg: string) => {
                if (!verifyOnBlur && blur) return;
                setLocalError(msg);
                onValidate?.(false);
            };

            const trimmed = val.trim();

            if (!trimmed) {
                setError('Email is required');
                return false;
            }

            if (!EMAIL_REGEX.test(trimmed)) {
                setError('Invalid email address');
                return false;
            }

            setLocalError(null);
            onValidate?.(true);
            return true;
        };

        useImperativeHandle(ref, () => ({
            validate: () => validate(value),
        }));

        const displayError = error ?? localError;

        const borderClass = displayError
            ? 'border-[#ef7878]'
            : 'border-[#27272c] group-hover:border-[#3a3a40] group-focus-within:border-[#4a4a52]';

        return (
            <div>
                <div className="group flex items-stretch h-14 w-full">
                    <div
                        className={`flex items-center px-3 bg-[#0e0e10] border border-r-0 rounded-l-[10px] transition-colors ${borderClass}`}
                    >
                        <Mail size={18} className="stroke-[#8b8b93]" />
                    </div>
                    <input
                        type="email"
                        inputMode="email"
                        autoComplete="email"
                        autoFocus
                        spellCheck={false}
                        placeholder="name@example.com"
                        value={value}
                        onChange={(e) => onChange(e.target.value)}
                        onBlur={() => validate(value, true)}
                        className={`flex-1 min-w-0 h-full px-3.5 bg-[#0e0e10] text-[#f4f4f5] text-[0.9rem] border rounded-r-[10px] outline-none transition-colors placeholder:text-[#8b8b93] ${borderClass}`}
                    />
                </div>
                {displayError && (
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 4, fontSize: 13, color: '#ef7878' }}>
                        <AlertCircle size={14} style={{ flexShrink: 0 }} />
                        {displayError}
                    </span>
                )}
            </div>
        );
    }
);

export default EmailInput;