import {
  ResponsiveContainer,
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  LabelList,
} from 'recharts';
import { formatNumber } from '../../utils/formatters';

const BAR_COLORS = ['#0B387C', '#0062D1', '#009BF8', '#56D4FA'];

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-xl border border-[#E2E8F0] bg-white px-3 py-2 shadow-md">
      <p className="text-[12px] font-medium text-[#64748B]">{item.name}</p>
      <p className="text-[14px] font-bold text-[#07143D] tabular-nums">
        {formatNumber(item.value)} projects
      </p>
    </div>
  );
}

export function ProjectsByStatusChart({ data }) {
  const maxVal = Math.max(...data.map((d) => d.value), 100);
  const useDefaultScale = maxVal <= 360;
  const yMax = useDefaultScale ? 400 : Math.ceil((maxVal * 1.18) / 50) * 50;

  return (
    <div className="h-[205px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RechartsBarChart data={data} margin={{ top: 20, right: 8, left: -18, bottom: 0 }} barSize={46}>
          <CartesianGrid strokeDasharray="3 0" vertical={false} stroke="#EDF2F8" />
          <XAxis
            dataKey="name"
            axisLine={false}
            tickLine={false}
            tick={{ fill: '#334155', fontSize: 12, fontWeight: 500 }}
            dy={6}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={{ fill: '#475569', fontSize: 11.5 }}
            domain={[0, yMax]}
            ticks={useDefaultScale ? [0, 50, 100, 150, 200, 250, 300, 350, 400] : undefined}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ fill: '#F1F7FF' }} />
          <Bar dataKey="value" radius={[7, 7, 0, 0]} isAnimationActive={false}>
            {data.map((entry, idx) => (
              <Cell key={entry.name} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
            ))}
            <LabelList
              dataKey="value"
              position="top"
              formatter={(v) => formatNumber(v)}
              style={{ fill: '#07143D', fontSize: 12.5, fontWeight: 700 }}
            />
          </Bar>
        </RechartsBarChart>
      </ResponsiveContainer>
    </div>
  );
}
