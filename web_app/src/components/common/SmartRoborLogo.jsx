import imgUpperOrbit from '../../assets/logo/upper-orbit.svg';
import imgLowerOrbit from '../../assets/logo/lower-orbit.svg';
import imgPaintedS from '../../assets/logo/painted-s.svg';
import imgPaintedR from '../../assets/logo/painted-r.svg';
import imgCobaltJoin from '../../assets/logo/cobalt-join.svg';
import imgLeftFleck from '../../assets/logo/left-fleck.svg';
import imgHighFleck from '../../assets/logo/high-fleck.svg';
import imgLowFleck from '../../assets/logo/low-fleck.svg';

export function SmartRoborLogo({ collapsed = false }) {
  return (
    <div className="flex items-center gap-2 select-none" aria-label="SmartRobor">
      {/* Official SmartRobor vector mark from Figma (49:44 aspect ratio) */}
      <div
        className={`relative shrink-0 overflow-clip ${
          collapsed ? 'h-[36px] w-[40px]' : 'h-[38px] w-[42px]'
        }`}
        aria-hidden="true"
      >
        <div className="absolute inset-[6.4%_15%_78.86%_38%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgUpperOrbit} />
        </div>
        <div className="absolute inset-[47.43%_40%_6.21%_7.29%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgLowerOrbit} />
        </div>
        <div className="absolute inset-[24%_40.2%_24.66%_16.2%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgPaintedS} />
        </div>
        <div className="absolute inset-[32.94%_13.38%_14.57%_54.4%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgPaintedR} />
        </div>
        <div className="absolute inset-[46.57%_41.24%_15.63%_34.6%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgCobaltJoin} />
        </div>
        <div className="absolute inset-[23.43%_14.4%_70%_80%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgLeftFleck} />
        </div>
        <div className="absolute inset-[18.86%_7.2%_75.14%_87.6%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgHighFleck} />
        </div>
        <div className="absolute inset-[28.86%_10.4%_65.14%_84.2%]">
          <img alt="" className="absolute inset-0 block max-w-none size-full" src={imgLowFleck} />
        </div>
      </div>

      {!collapsed && (
        <span
          className="text-[22px] font-bold leading-none tracking-[-0.01em] whitespace-nowrap pt-0.5"
          style={{ fontFamily: "'Kalam', 'Inter', cursive, sans-serif" }}
        >
          <span className="text-[#08254F]">Smart</span>
          <span className="text-[#064DBD]">Robor</span>
        </span>
      )}
    </div>
  );
}
