import { getInitials } from '../../utils/formatters';

const AVATAR_TONES = [
  { bg: 'bg-[#D7EAFF]', text: 'text-[#0057E7]' },
  { bg: 'bg-[#DDEEFF]', text: 'text-[#004EC9]' },
  { bg: 'bg-[#E0F2FE]', text: 'text-[#0369A1]' },
  { bg: 'bg-[#DBEAFE]', text: 'text-[#1D4ED8]' },
];

function hashName(name = '') {
  let hash = 0;
  for (let i = 0; i < name.length; i += 1) {
    hash = (hash * 31 + name.charCodeAt(i)) % AVATAR_TONES.length;
  }
  return Math.abs(hash);
}

export function Avatar({ name, size = 'md', variant = 'soft', className = '' }) {
  const initials = getInitials(name);
  const sizeClass =
    size === 'sm'
      ? 'h-7 w-7 text-[11px]'
      : size === 'lg'
        ? 'h-14 w-14 text-[20px]'
        : size === 'xl'
          ? 'h-16 w-16 text-[22px]'
          : 'h-9 w-9 text-[13px]';

  if (variant === 'solid') {
    return (
      <div
        className={`flex shrink-0 items-center justify-center rounded-full bg-[#0057E7] font-bold text-white select-none ${sizeClass} ${className}`}
        aria-hidden="true"
      >
        {initials}
      </div>
    );
  }

  const tone = AVATAR_TONES[hashName(name)];
  return (
    <div
      className={`flex shrink-0 items-center justify-center rounded-full font-bold select-none ${tone.bg} ${tone.text} ${sizeClass} ${className}`}
      aria-hidden="true"
    >
      {initials}
    </div>
  );
}
