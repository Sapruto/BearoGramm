import { parsePhoneNumberWithError } from 'libphonenumber-js';
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { MuiOtpInput } from 'mui-one-time-password-input';
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useVerifyCode } from '../../shared/hooks/auth/useVerifyCode';
import { withPreventDefault } from '../../shared/lib/withPreventDefault';
import { useAuthStore } from "../../store/authStore";
import type { AuthCreator } from '../../shared/api/auth';

const AuthVerifyPage = () => {
    const navigate = useNavigate();
    const [otp, setOtp] = useState('');
    const { phone, email, authType, setAuthToken, setToken, setUserUUID } = useAuthStore();

    const { mutate: verifyCode, isPending } = useVerifyCode();

    const identifier = authType === 'email' ? email : phone;

    useEffect(() => {
        if (!identifier) {
            navigate("/auth/phone", { replace: true });
        }
    }, []);

    const identifierFormatted = useMemo(() => {
        if (!identifier) return '';
        if (authType === 'email') return identifier;
        try {
            return parsePhoneNumberWithError(identifier).format("INTERNATIONAL");
        } catch {
            return identifier;
        }
    }, [identifier, authType]);

    const handleChange = (newValue: string) => {
        setOtp(newValue);

        if (newValue.length === 5 && newValue != otp) {
            submitCode(newValue);
        }
    };

    const submitCode = (code: string) => {
        if (isPending)
            return;

        const creator: AuthCreator = authType === 'email'
            ? { auth_type: 'email', email, credential: code }
            : { auth_type: 'phone', phone_number: phone, credential: code };

        verifyCode(
            { creator },
            {
                onSuccess: (data) => {
                    if (data.requires_profile_setup) {
                        setAuthToken(data.token_to_profile_setup);
                        navigate("/auth/profile", { replace: true });
                        return;
                    }

                    setToken(data.user_dto.token);
                    setUserUUID(data.user_dto.user.uuid);

                    navigate("/chats", { replace: true });
                }
            }
        );
    };

    const handleVerify = () => {
        if (otp.length !== 5)
            return;

        submitCode(otp);
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-[#0a0a0b]">
            <form onSubmit={withPreventDefault(handleVerify)} className="w-120 bg-[#131316] border border-[#1f1f23] rounded-2xl px-14 py-12">
                <div className="w-12 h-12 rounded-full bg-[#132414] flex items-center justify-center mb-6">
                    <ShieldCheck size={22} className="stroke-[#6fbf6f]" />
                </div>

                <h1 className="text-[22px] font-medium text-[#f4f4f5] mb-1.5">Enter the code</h1>
                <p className="text-sm text-[#8b8b93] mb-8 leading-relaxed">
                    A 5-digit code has been sent to <span className="text-[#f4f4f5] font-medium break-all">{identifierFormatted}</span>
                </p>

                <MuiOtpInput
                    autoFocus
                    length={5}
                    value={otp}
                    onChange={handleChange}
                    TextFieldsProps={{
                        placeholder: '',
                        sx: {
                            '& .MuiOutlinedInput-root': {
                                height: 56,
                                fontSize: '20px',
                            },
                        },
                    }}
                    className="mb-6"
                />

                <button
                    type='submit'
                    disabled={isPending}
                    className="w-full h-10.5 mb-2 rounded-[10px] bg-[#f4f4f5] text-[#0a0a0b] text-[15px] font-medium hover:bg-[#d4d4d8] transition-colors"
                >
                    Verify
                </button>
                <button
                    type="button"
                    className="w-full h-10.5 rounded-[10px] border border-[#27272c] text-[#f4f4f5] text-[15px] font-medium flex items-center justify-center gap-1.5 hover:bg-[#1a1a1d] transition-colors"
                    onClick={() => navigate("/auth/phone")}
                >
                    <ArrowLeft size={15} />
                    {authType === 'email' ? 'Change email' : 'Change number'}
                </button>
            </form>
        </div>
    );
};

export default AuthVerifyPage;