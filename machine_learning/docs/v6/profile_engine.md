# Profile Engine

Profile accepts partial values. PUT merges supplied fields. Omitted keys retain values. Send null for optional scalars or [] for lists to clear them. Province changes discard prior site filters. A new currency removes prior money fields unless explicitly resubmitted. A supplied site must resolve within its stated census polygon.

Completeness counts budget, currency, province, premises, experience, reserve and available weekly hours. Online profiles omit premises. Skipping suppresses a prompt while retaining the missing marker. This measures information supplied only. Free text about goals, training and equipment is context. The engine never credits unspecified equipment values. Set equipment_credit explicitly in a simulation. A reported working_capital is not additional investment funds.
