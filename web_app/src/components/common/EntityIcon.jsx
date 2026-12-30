import {
  Coffee,
  Croissant,
  Sprout,
  CupSoda,
  Scissors,
  Bike,
  Package,
  Box,
  Wrench,
  Leaf,
  ShoppingCart,
  Settings,
  Store,
  FileText,
  Truck,
  Palette,
  Bean,
  Wheat,
  Layers,
} from 'lucide-react';

const ICON_MAP = {
  coffee: Coffee,
  bakery: Croissant,
  farm: Sprout,
  juice: CupSoda,
  silk: Scissors,
  bike: Bike,
  package: Package,
  box: Box,
  tools: Wrench,
  leaf: Leaf,
  cart: ShoppingCart,
  gear: Settings,
  store: Store,
  document: FileText,
  truck: Truck,
  palette: Palette,
  beans: Bean,
  cups: CupSoda,
  flour: Wheat,
};

export function EntityIcon({ name = 'store', size = 'md', className = '' }) {
  const Icon = ICON_MAP[name] || Layers;
  const boxSize = size === 'sm' ? 'h-8 w-8 rounded-lg' : 'h-9 w-9 rounded-[10px]';
  const iconSize = size === 'sm' ? 'h-4 w-4' : 'h-[18px] w-[18px]';
  return (
    <div
      className={`flex shrink-0 items-center justify-center bg-[#E6F2FF] text-[#0057E7] ${boxSize} ${className}`}
      aria-hidden="true"
    >
      <Icon className={iconSize} strokeWidth={1.9} />
    </div>
  );
}
