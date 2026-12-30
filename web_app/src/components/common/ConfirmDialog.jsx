import { AlertTriangle } from 'lucide-react';
import { Modal } from './Modal';

export function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'primary',
  loading = false,
}) {
  const isDanger = variant === 'danger';

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      maxWidth="max-w-md"
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            disabled={loading}
            className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className={`h-9 rounded-[10px] px-4 text-[13.5px] font-semibold text-white transition cursor-pointer disabled:opacity-60 ${
              isDanger
                ? 'bg-[#DC2626] hover:bg-[#B91C1C]'
                : 'bg-[#0057E7] hover:bg-[#0046BD]'
            }`}
          >
            {loading ? 'Processing...' : confirmLabel}
          </button>
        </>
      }
    >
      <div className="flex items-start gap-3">
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
            isDanger ? 'bg-[#FEE2E2] text-[#DC2626]' : 'bg-[#E6F2FF] text-[#0057E7]'
          }`}
        >
          <AlertTriangle className="h-5 w-5" />
        </div>
        <p className="text-[14px] leading-relaxed text-[#334155]">{message}</p>
      </div>
    </Modal>
  );
}
