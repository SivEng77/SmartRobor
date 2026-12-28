# Financial assumptions

All components use the same declared USD or KHR unit. The simulation catalog is USD only. No conversion is performed. Inputs use Decimal with up to two currency decimals. Results are rounded half up for display. Supply zero explicitly for known absent costs. A zero deposit is the default. Unknown sales leave profit, return and forecast blank.

- Usable capital equals investment less emergency reserve. Startup sums equipment, opening stock, setup and rental deposit.
- Fixed monthly costs sum rent, payroll, utilities and other fixed costs. Working capital covers the chosen months of fixed costs. Required capital adds startup and working capital. Gap is the positive excess over usable capital.
- Variable expense equals revenue times one minus the contribution ratio. Gross profit subtracts supplied cost of goods, already included in variable costs. Operating profit subtracts variable and fixed costs from sales. Net profit also deducts user-entered tax and interest when supplied.
- Break-even revenue divides fixed expenses by the positive contribution ratio. Units divide that amount by unit price and round up. Zero contribution yields no reported threshold.
- Monthly cash flow approximates net profit if known, otherwise operating profit. Payback divides required capital by positive flow. Annual simple ROI percent equals 1,200 times monthly net profit divided by positive required capital. Compare only net profit to an income goal.
- Initial operating cash subtracts startup from usable funds. Working capital remains liquid. Month t adds t times monthly cash flow. Negative balances show unfunded needs. Runway divides nonnegative initial cash by the monthly loss. A non-burning case has no finite exhaustion estimate.
- Multipliers default to 0.8, 1 and 1.2 on sales and cost of goods. Taxes and interest stay fixed. These are adjustable stress tests. No seasonality, receivables, financing principal, depreciation, owner drawings or inflation is modeled.

The test case uses USD 4,000 usable, startup 2,100, fixed 560, three months of working capital and 55% contribution. Required funds are 3,780. Break-even sales are 1,018.18. With hypothetical sales of 2,000 and tax plus interest of 40, monthly net is 500. These are arithmetic checks only.