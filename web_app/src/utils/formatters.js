export function formatNumber(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '0';
  }
  return new Intl.NumberFormat('en-US').format(Number(value));
}

export function formatCurrency(value, options = {}) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  const hasDecimals = num % 1 !== 0;
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: options.alwaysDecimals ? 2 : hasDecimals ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatUsdRange(min, max) {
  if (min === null || min === undefined || max === null || max === undefined) {
    return '—';
  }
  const minStr = Number(min) % 1 === 0 ? Number(min).toLocaleString('en-US') : Number(min).toFixed(2);
  const maxStr = Number(max) % 1 === 0 ? Number(max).toLocaleString('en-US') : Number(max).toFixed(2);
  return `$${minStr}–${maxStr}`;
}

export function formatDate(dateInput) {
  if (!dateInput) return '—';
  const date = typeof dateInput === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(dateInput)
    ? new Date(`${dateInput}T00:00:00Z`)
    : new Date(dateInput);
  if (Number.isNaN(date.getTime())) return String(dateInput);
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date);
}

export function formatPeriodMonth(dateInput) {
  if (!dateInput) return '—';
  if (/^[A-Za-z]{3}\s+\d{4}$/.test(dateInput)) return dateInput;
  const date = typeof dateInput === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(dateInput)
    ? new Date(`${dateInput}T00:00:00Z`)
    : new Date(dateInput);
  if (Number.isNaN(date.getTime())) return String(dateInput);
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date);
}

export function maskPhoneNumber(phone) {
  if (!phone) return '—';
  const raw = String(phone).trim();
  if (raw.includes('***')) return raw;
  const digits = raw.replace(/\D/g, '');
  if (digits.length < 6) return raw;
  if (digits.startsWith('855') && digits.length >= 11) {
    const prefix = digits.slice(3, 5);
    const suffix = digits.slice(-3);
    return `+855 ${prefix} *** ${suffix}`;
  }
  const head = digits.slice(0, 3);
  const tail = digits.slice(-3);
  return `${raw.startsWith('+') ? '+' : ''}${head} *** ${tail}`;
}

export function getInitials(name) {
  if (!name) return 'SR';
  const parts = String(name).trim().split(/\s+/).filter(Boolean);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function formatUnitPrice(price, unitLabel) {
  if (price === null || price === undefined) return '—';
  const formatted = formatCurrency(price);
  if (!unitLabel) return formatted;
  const lower = unitLabel.toLowerCase();
  if (lower === 'each' || lower === 'unit') {
    return `${formatted} each`;
  }
  if (lower.startsWith('per ')) {
    return `${formatted} ${lower}`;
  }
  return `${formatted} per ${lower}`;
}

export const CAMBODIA_PROVINCES = [
  'Phnom Penh',
  'Siem Reap',
  'Battambang',
  'Kampot',
  'Takeo',
  'Kandal',
  'Preah Sihanouk',
  'Kampong Cham',
  'Kampong Speu',
  'Kampong Thom',
  'Banteay Meanchey',
  'Prey Veng',
  'Svay Rieng',
  'Pursat',
  'Kratie',
  'Koh Kong',
  'Kep',
  'Ratanakiri',
  'Mondulkiri',
  'Kampong Chhnang',
  'Pailin',
  'Preah Vihear',
  'Stung Treng',
  'Oddar Meanchey',
  'Tboung Khmum',
];
