import type { Gender } from '@/shared/api/profile';
import { GENDER_LABELS } from '@/shared/components/ProfileCard/ProfileCard';
import { ColorPicker, ColorPickerArea, ColorPickerContent, ColorPickerEyeDropper, ColorPickerHueSlider, ColorPickerTrigger } from '@/vendor/ui/color-picker';
import { getColor } from 'colorthief';
import { Camera, ChevronDown, UserRound } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { withPreventDefault } from '../../shared/lib/withPreventDefault';
import { useCreateProfile } from '@/shared/hooks/auth/useCreateProfile';
import { useAuthStore } from '@/store/authStore';

const GENDERS = Object.keys(GENDER_LABELS) as Gender[];
const USERNAME_REGEX = /^[a-zA-Z0-9_]{3,32}$/;
const BIO_MAX = 256;
const DEFAULT_BANNER = '#5b9bd8';
const PRESETS = ['#5b9bd8', '#6366f1', '#a855f7', '#ec4899', '#ef4444', '#f59e0b', '#22c55e', '#3f3f46'];

const FOCUS = 'focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3f3f46]';
const FIELD =
    'w-full rounded-lg border border-[#27272a] bg-[#1a1a1d] px-3 py-2 text-sm text-[#f4f4f5] placeholder:text-[#71717a] outline-none transition-colors focus:border-[#3f3f46]';

const Field = ({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) => (
    <label className="flex flex-col gap-1.5">
        <span className="text-xs font-medium text-[#a1a1aa]">{label}</span>
        {children}
        {error && <span className="text-xs text-red-400">{error}</span>}
    </label>
);

const ProfileSettingsPage = () => {
    const { mutate: createProfile, isPending } = useCreateProfile();
    const navigate = useNavigate();
    const fileInputRef = useRef<HTMLInputElement>(null);
    const bannerTouched = useRef(false);

    const [name, setName] = useState('');
    const [username, setUsername] = useState('');
    const [usernameBlurred, setUsernameBlurred] = useState(false);
    const [bio, setBio] = useState('');
    const [gender, setGender] = useState<Gender | ''>('');
    const [banner, setBanner] = useState(DEFAULT_BANNER);
    const [avatar, setAvatar] = useState<{ file: File; url: string } | null>(null);
    const [showMore, setShowMore] = useState(false);

    const { authToken, setToken, setUserUUID } = useAuthStore();

    useEffect(() => {
        return () => {
            if (avatar) URL.revokeObjectURL(avatar.url);
        };
    }, [avatar]);

    const trimmedName = name.trim();
    const trimmedUsername = username.trim();
    const usernameValid = USERNAME_REGEX.test(trimmedUsername);
    const canSubmit = trimmedName.length > 0 && usernameValid && !isPending;

    const handleAvatar = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        e.target.value = '';
        if (!file) return;

        setAvatar({ file, url: URL.createObjectURL(file) });

        if (bannerTouched.current) return;
        try {
            const bitmap = await createImageBitmap(file);
            const color = await getColor(bitmap);
            bitmap.close();
            if (color && !bannerTouched.current) setBanner(color.hex());
        } catch (err) {
            console.warn('Failed to extract color', err);
        }
    };

    const pickBanner = (color: string) => {
        bannerTouched.current = true;
        setBanner(color);
    };

    const handleSave = () => {
        if (!canSubmit) return;

        createProfile(
            {
                token: authToken,
                // name: trimmedName,
                username: trimmedUsername,
                // banner_color: banner,
                // ...(bio.trim() && { bio: bio.trim() }),
                // ...(gender && { gender }),
                // ...(avatar && { avatar_media: avatar.file }),
            },
            {
                onSuccess: (data) => {
                    setToken(data.token);
                    setUserUUID(data.user.uuid);

                    navigate('/chats', { replace: true });
                },
            },
        );
    };

    return (
        <div className="flex min-h-screen items-center justify-center bg-[#0a0a0b] p-4 font-['Radio_Canada_Big',sans-serif] text-[#f4f4f5]">
            <form
                onSubmit={withPreventDefault(handleSave)}
                className="flex w-full max-w-md flex-col gap-5 rounded-[14px] border border-[#1f1f23] bg-[#0f0f11] p-6 shadow-[0_24px_60px_rgba(0,0,0,0.6)]"
            >
                <div>
                    <h1 className="text-[22px] font-medium">Create your profile</h1>
                    <p className="mt-1 text-sm text-[#a1a1aa]">Choose how friends will see you.</p>
                </div>

                <input ref={fileInputRef} type="file" accept="image/*" hidden onChange={handleAvatar} />

                <div className="flex items-center gap-3 rounded-xl border border-[#27272c] bg-[#1a1a1d] px-3 py-2.5">
                    <button
                        type="button"
                        onClick={() => fileInputRef.current?.click()}
                        disabled={isPending}
                        title="Upload avatar"
                        className={`group relative h-10 w-10 shrink-0 rounded-full cursor-pointer ${FOCUS}`}
                        style={{ boxShadow: `0 0 0 2px ${banner}` }}
                    >
                        {avatar ? (
                            <img src={avatar.url} alt="" className="h-full w-full rounded-full object-cover" />
                        ) : (
                            <span className="flex h-full w-full items-center justify-center rounded-full bg-[#27272c] text-sm font-medium text-[#d4d4d8]">
                                {trimmedName ? trimmedName[0].toUpperCase() : <UserRound size={18} />}
                            </span>
                        )}
                        <span className="absolute inset-0 flex items-center justify-center rounded-full bg-black/50 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
                            <Camera size={14} />
                        </span>
                    </button>
                    <div className="flex min-w-0 flex-col gap-0.5">
                        <span className={`truncate text-sm ${trimmedName ? 'text-[#f4f4f5]' : 'text-[#52525b]'}`}>
                            {trimmedName || 'Your name'}
                        </span>
                        <span className={`truncate text-xs ${trimmedUsername ? 'text-[#8b8b93]' : 'text-[#52525b]'}`}>
                            {trimmedUsername ? `@${trimmedUsername}` : '@username'}
                        </span>
                    </div>
                </div>

                <Field label="Name">
                    <input
                        type="text"
                        autoFocus
                        value={name}
                        maxLength={64}
                        placeholder="Your name"
                        onChange={(e) => setName(e.target.value)}
                        className={FIELD}
                    />
                </Field>

                <Field
                    label="Username"
                    error={usernameBlurred && !usernameValid ? '3–32 chars: letters, digits, _' : undefined}
                >
                    <div className="relative">
                        <span className="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-[#71717a]">@</span>
                        <input
                            type="text"
                            value={username}
                            maxLength={32}
                            placeholder="username"
                            spellCheck={false}
                            onChange={(e) => setUsername(e.target.value.replace(/^@/, '').replace(/\s/g, ''))}
                            onBlur={() => setUsernameBlurred(true)}
                            className={`${FIELD} pl-7 ${usernameBlurred && !usernameValid ? 'border-red-500/50' : ''}`}
                        />
                    </div>
                </Field>

                <div className="flex flex-col gap-4">
                    <button
                        type="button"
                        aria-expanded={showMore}
                        onClick={() => setShowMore((v) => !v)}
                        className={`flex items-center gap-1.5 self-start rounded-md text-sm text-[#a1a1aa] transition-colors hover:text-[#f4f4f5] cursor-pointer ${FOCUS}`}
                    >
                        <ChevronDown size={14} className={`transition-transform ${showMore ? 'rotate-180' : ''}`} />
                        Customize
                    </button>

                    {showMore && (
                        <div className="flex flex-col gap-4">
                            <Field label="Gender">
                                <select
                                    value={gender}
                                    onChange={(e) => setGender(e.target.value as Gender | '')}
                                    className={`${FIELD} cursor-pointer`}
                                >
                                    <option value="" className="bg-[#18181b]">Not specified</option>
                                    {GENDERS.map((g) => (
                                        <option key={g} value={g} className="bg-[#18181b]">
                                            {GENDER_LABELS[g]}
                                        </option>
                                    ))}
                                </select>
                            </Field>

                            <Field label={`About me (${bio.length}/${BIO_MAX})`}>
                                <textarea
                                    value={bio}
                                    rows={3}
                                    maxLength={BIO_MAX}
                                    placeholder="Tell something about yourself"
                                    onChange={(e) => setBio(e.target.value)}
                                    className={`${FIELD} resize-none`}
                                />
                            </Field>

                            <div className="flex flex-col gap-1.5">
                                <span className="text-xs font-medium text-[#a1a1aa]">Banner color</span>

                                <div className="flex flex-wrap items-center gap-2">
                                    {PRESETS.map((c) => (
                                        <button
                                            key={c}
                                            type="button"
                                            aria-label={`Banner color ${c}`}
                                            aria-pressed={banner.toLowerCase() === c}
                                            onClick={() => pickBanner(c)}
                                            style={{ backgroundColor: c }}
                                            className={`h-6 w-6 cursor-pointer rounded-full border-2 transition-transform hover:scale-110 ${FOCUS} ${banner.toLowerCase() === c ? 'border-[#f4f4f5]' : 'border-transparent'
                                                }`}
                                        />
                                    ))}

                                    <ColorPicker
                                        defaultValue={banner}
                                        defaultFormat="hex"
                                        onValueChange={(value) => pickBanner(value)}
                                    >
                                        <ColorPickerTrigger asChild>
                                            <button
                                                type="button"
                                                title="Custom color"
                                                aria-label="Choose custom banner color"
                                                className={`h-6 w-6 cursor-pointer rounded-full border border-[#3f3f46] bg-[conic-gradient(red,yellow,lime,cyan,blue,magenta,red)] ${FOCUS}`}
                                            />
                                        </ColorPickerTrigger>

                                        <ColorPickerContent>
                                            <ColorPickerArea />

                                            <div className="flex items-center gap-2">
                                                <ColorPickerEyeDropper />
                                                <ColorPickerHueSlider className="flex-1" />
                                            </div>

                                            <div className="flex h-8 items-center rounded-md border border-input px-2 text-sm focus-within:ring-1 focus-within:ring-ring">
                                                <span className="text-muted-foreground">#</span>

                                                <input
                                                    value={banner.slice(1).toUpperCase()}
                                                    onChange={(e) => {
                                                        const hex = e.target.value
                                                            .replace(/[^0-9a-f]/gi, '')
                                                            .slice(0, 6);

                                                        if (/^[0-9a-f]{6}$/i.test(hex)) {
                                                            pickBanner(`#${hex.toLowerCase()}`);
                                                        }
                                                    }}
                                                    spellCheck={false}
                                                    maxLength={6}
                                                    className="w-full bg-transparent pl-1 font-mono uppercase outline-none"
                                                />
                                            </div>
                                        </ColorPickerContent>
                                    </ColorPicker>
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                <button
                    type="submit"
                    disabled={!canSubmit}
                    className={`w-full rounded-lg border border-[#3f3f46] bg-[#27272a] px-3.5 py-2.5 text-sm font-medium text-[#f4f4f5] transition-colors hover:bg-[#3f3f46] disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-[#27272a] cursor-pointer ${FOCUS}`}
                >
                    {isPending ? 'Creating...' : 'Create profile'}
                </button>
            </form>
        </div>
    );
};

export default ProfileSettingsPage;