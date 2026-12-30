import {
  ResponsiveContainer,
  AreaChart as RechartsAreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { formatNumber } from '../../utils/formatters';

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-xl border border-[#E2E8F0] bg-white px-3.5 py-2 shadow-md">
      <p className="text-[11.5px] font-medium text-[#64748B]">{item.fullDate || item.label}</p>
      <p className="mt-0.5 text-[13.5px] font-bold text-[#07143D] tabular-nums">
        {formatNumber(item.value)} active users
      </p>
    </div>
  );
}

export function ActiveUsersChart({ data }) {
  const maxVal = data.length ? Math.max(...data.map((d) => d.value)) : 1600;
  const minVal = data.length ? Math.min(...data.map((d) => d.value)) : 600;
  const useDefaultScale = minVal >= 600 && maxVal <= 1650;

  return (
    <div className="h-[205px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RechartsAreaChart data={data} margin={{ top: 12, right: 12, left: -12, bottom: 0 }}>
          <defs>
            <linearGradient id="activeUsersFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0094FF" stopOpacity={0.34} />
              <stop offset="95%" stopColor="#0094FF" stopOpacity={0.03} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 0" vertical={false} stroke="#EDF2F8" />
          <XAxis
            dataKey="label"
            axisLine={false}
            tickLine={false}
            tick={{ fill: '#475569', fontSize: 11.5 }}
            dy={6}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={{ fill: '#475569', fontSize: 11.5 }}
            tickFormatter={(v) => formatNumber(v)}
            domain={useDefaultScale ? [600, 1600] : ['auto', 'auto']}
            ticks={useDefaultScale ? [600, 800, 1000, 1200, 1400, 1600] : undefined}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ stroke: '#BFD9FF', strokeDasharray: '4 4' }} />
          <Area
            type="monotone"
            dataKey="value"
            stroke="#008CF5"
            strokeWidth={2.6}
            fill="url(#activeUsersFill)"
            isAnimationActive={false}
            dot={{ r: 4, fill: '#FFFFFF', stroke: '#008CF5', strokeWidth: 2.4 }}
            activeDot={{ r: 5.5, fill: '#FFFFFF', stroke: '#0057E7', strokeWidth: 2.8 }}
          />
        </RechartsAreaChart>
      </ResponsiveContainer>
    </div>
  );
}
