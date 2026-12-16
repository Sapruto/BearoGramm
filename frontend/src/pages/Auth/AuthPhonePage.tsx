import { parsePhoneNumberWithError } from 'libphonenumber-js';
import { Mail } from 'lucide-react';
import { useRef, useState } from "react";
import { useNavigate } from 'react-router-dom';
import { useSendVerifyCode } from '../../shared/hooks/auth/useSendCode';
import { withPreventDefault } from '../../shared/lib/withPreventDefault';
import { useAuthStore, type AuthType } from '../../store/authStore';
import EmailInput, { type EmailInputRef } from './EmailInput';
import PhoneNumberInput, { type PhoneNumberInputRef } from "./PhoneNumberInput";

const AuthPhonePage = () => {
    const navigate = useNavigate();
    const {
        phone: phoneStore, email: emailStore, authType,
        setPhone: setPhoneStore, setEmail: setEmailStore, setAuthType,
    } = useAuthStore();

    const [mode, setMode] = useState<AuthType>(authType ?? 'phone');
    const [phone, setPhone] = useState(phoneStore ?? '');
    const [email, setEmail] = useState(emailStore ?? '');

    const { mutate: sendCode, isPending } = useSendVerifyCode();
    const phoneInputRef = useRef<PhoneNumberInputRef>(null);
    const emailInputRef = useRef<EmailInputRef>(null);

    const handleSendCode = () => {
        if (isPending)
            return;

        if (mode === 'phone') {
            if (!phoneInputRef.current?.validate())
                return;

            const rawPhone = parsePhoneNumberWithError(phone).number;

            sendCode(
                { creator: { auth_type: 'phone', phone_number: rawPhone, credential: '' } },
                {
                    onSuccess: () => {
                        setPhoneStore(rawPhone);
                        setAuthType('phone');
                        navigate("/auth/verify");
                    }
                }
            );
            return;
        }

        if (!emailInputRef.current?.validate())
            return;

        const normalizedEmail = email.trim().toLowerCase();

        sendCode(
            { creator: { auth_type: 'email', email: normalizedEmail, credential: '' } },
            {
                onSuccess: () => {
                    setEmailStore(normalizedEmail);
                    setAuthType('email');
                    navigate("/auth/verify");
                }
            }
        );
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-[#0a0a0b]">
            <form onSubmit={withPreventDefault(handleSendCode)} className="w-120 bg-[#131316] border border-[#1f1f23] rounded-2xl px-14 py-12">
                <div className="w-12 h-12 rounded-full bg-[#14243d] flex items-center justify-center mb-6">
                    {mode === 'phone' ? (
                        <svg viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-5.5 h-5.5 stroke-[#5b9bd8]">
                            <rect x="7" y="2" width="10" height="20" rx="2" />
                            <path d="M11 18h2" />
                        </svg>
                    ) : (
                        <Mail size={22} className="stroke-[#5b9bd8]" />
                    )}
                </div>

                <h1 className="text-[22px] font-medium text-[#f4f4f5] mb-1.5">
                    {mode === 'phone' ? 'Enter your phone number' : 'Enter your email'}
                </h1>
                <p className="text-sm text-[#8b8b93] mb-6 leading-relaxed">
                    {mode === 'phone'
                        ? 'A verification code will be sent to your phone number.'
                        : 'A verification code will be sent to your email address.'}
                </p>

                <div className="flex p-1 mb-6 rounded-[10px] bg-[#0e0e10] border border-[#27272c]">
                    {(['phone', 'email'] as const).map((m) => (
                        <button
                            key={m}
                            type="button"
                            onClick={() => setMode(m)}
                            className={`flex-1 h-8 rounded-lg text-sm font-medium transition-colors ${mode === m
                                ? 'bg-[#1f1f23] text-[#f4f4f5]'
                                : 'text-[#8b8b93] hover:text-[#f4f4f5]'
                                }`}
                        >
                            {m === 'phone' ? 'Phone' : 'Email'}
                        </button>
                    ))}
                </div>

                {mode === 'phone' ? (
                    <PhoneNumberInput ref={phoneInputRef} value={phone} onChange={setPhone} />
                ) : (
                    <EmailInput ref={emailInputRef} value={email} onChange={setEmail} />
                )}

                <button
                    type='submit'
                    disabled={isPending}
                    className="w-full h-10.5 mt-6 rounded-[10px] bg-[#f4f4f5] text-[#0a0a0b] text-[15px] font-medium hover:bg-[#d4d4d8] transition-colors"
                >
                    Send code
                </button>
            </form>
        </div>
    );
};

export default AuthPhonePage;