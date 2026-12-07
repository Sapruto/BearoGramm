import { Dialog } from '@mui/material';
import { BarChart3 } from 'lucide-react';
import PollForm, { type PollDraft } from './PollForm';

type Props = {
    open: boolean;
    onClose: () => void;
    onSubmit: (poll: PollDraft) => void;
    isPending?: boolean;
};

const CreatePollDialog = ({ open, onClose, onSubmit, isPending = false }: Props) => (
    <Dialog
        open={open}
        onClose={() => {
            if (!isPending) onClose();
        }}
        slotProps={{
            backdrop: { sx: { backgroundColor: 'rgba(0, 0, 0, 0.75)' } },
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
                    m: 2,
                },
            },
        }}
    >
        <div className="px-6 pt-6 pb-5 flex flex-col items-center text-center">
            <div className="w-11 h-11 rounded-full border bg-[#1a1a1d] border-[#27272a] flex items-center justify-center">
                <BarChart3 size={20} className="text-[#d4d4d8]" />
            </div>
            <h2 className="mt-4 text-base font-medium text-[#f4f4f5]">Create poll</h2>
        </div>

        <PollForm onSubmit={onSubmit} isPending={isPending} />
    </Dialog>
);

export default CreatePollDialog;