import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';
import { formatNumber } from '../../utils/formatters';

const ROLE_COLORS = ['#0B387C', '#0073F5', '#4DC9FA'];

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-xl border border-[#E2E8F0] bg-white px-3 py-2 shadow-md">
      <p className="text-[12px] font-medium text-[#64748B]">{item.name}</p>
      <p className="text-[14px] font-bold text-[#07143D] tabular-nums">
        {formatNumber(item.value)} users
      </p>
    </div>
  );
}

export function UsersByRoleChart({ data, totalLabel = 'Total Users' }) {
  const total = data.reduce((sum, item) => sum + Number(item.value || 0), 0);

  return (
    <div className="flex h-[205px] flex-col items-center justify-center gap-4 sm:flex-row sm:gap-3">
      <div className="relative h-[180px] w-[180px] shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={52}
              outerRadius={84}
              startAngle={90}
              endAngle={-270}
              paddingAngle={1.5}
              stroke="#FFFFFF"
              strokeWidth={2}
              isAnimationActive={false}
            >
              {data.map((entry, idx) => (
                <Cell key={entry.name} fill={ROLE_COLORS[idx % ROLE_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-[22px] font-extrabold leading-tight text-[#07143D] tabular-nums">
            {formatNumber(total)}
          </span>
          <span className="mt-0.5 text-[11.5px] font-medium text-[#64748B]">{totalLabel}</span>
        </div>
      </div>

      <div className="flex w-full max-w-[200px] flex-col gap-3.5 pr-1">
        {data.map((item, idx) => (
          <div key={item.name} className="flex items-center justify-between gap-3 text-[13px]">
            <div className="flex items-center gap-2 min-w-0">
              <span
                className="h-2.5 w-2.5 shrink-0 rounded-full"
                style={{ backgroundColor: ROLE_COLORS[idx % ROLE_COLORS.length] }}
              />
              <span className="truncate font-medium text-[#334155]">{item.name}</span>
            </div>
            <span className="font-semibold text-[#07143D] tabular-nums">
              {formatNumber(item.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
