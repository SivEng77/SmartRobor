# V5.1 diagnosis · Battambang

## Reproduction
Chrome submitted this exact message first in a new session, then after a company search that returned zero matches.

> ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ ចង់បើកអាជីវកម្មនៅខេត្តបាត់ដំបង។
> តើខ្ញុំគួររកស៊ីអ្វី? សូមណែនាំអាជីវកម្មចំនួន ៣
> និងវិភាគហានិភ័យ។

See the original [HTML request and SSE result trace](before_1440.json). Each entry records the submitted payload, parsed final event and number of empty tables left in the chat. These are generated test conversations.

## Failure path
1. The V5 assistant submitted text, language, profile fields and the previous response context through POST /api/v5/chat/stream. The form supplied top_n = 5. The original API rejected an explicit auto language value, although the browser normally sent null.
2. V5 normalized the amount and currency correctly. Substring matching found the same Khmer place name twice in the administrative hierarchy. Battambang province became a district as well. Siem Reap could even populate a commune.
3. The original rules stopped at the first match. The precise prompt did select recommend_business on both runs. It lost the requested count and risk analysis. Other phrasing containing directory keywords could take precedence over recommendations. Prior query and grouping fields persisted after the user changed tasks.
4. The ranking schema required coordinates, reserve, rent limit and usable space. Chat returned a missing-fields response before running the recommendation engine, retrieval or Ollama. Changing models alone could not fix this.
5. In the second run the earlier zero-result lookup had an empty items array. JavaScript treated that array as truthy and rendered a header-only table. Redrawing conversation history kept that table visible next to the clarification. The old query also remained in context. The recorded prompt did not itself dispatch a directory search.

## Correction
V5.1 resolves multiple signals, accepts auto, normalizes alternate spellings and requires administrative context for a district or commune. New requirements replace old query filters. The assistant first checks which information is available. With budget, currency and province, the preliminary path uses the existing simulated catalog, Finance calculator, V4 weights and shared scoring function. It excludes unobserved factors from the score. It uses the existing default of three months of working capital and zero reserve unless supplied. The answer states these assumptions. No provincial centroid or fabricated site is used.

A complete profile uses the existing V4 site engine. Partial profiles use provincial OSM category counts and broader registry counts only. The composite response includes financial, market, competition and risk fields for each option. These are facets of one ranking operation. Separate personal financial scenarios require user inputs. Without a budget or province the assistant asks for missing information. An empty result creates no table.

The local model is constrained to approved explanations and references. Only validated responses are delivered as text deltas and a final structured event. Stopping the stream signals the local model reader to close on its next chunk. An already running SQLite operation or embedding call can finish. Chat history remains in browser memory until reload.