# Structured local routing

Run python -m src.v6_5.bench with Ollama online. The 200 live Qwen3 4B requests pair 100 Khmer and 100 English prompts across ten patterns and 25 jurisdictions. All returned JSON. Correct tool selection was 35/100 in Khmer and 54/100 in English. Exact canonical province agreement was 9/100 and 94/100 respectively. Transliteration affects this strict criterion. Amount or null matched in all cases.

Median latency was 0.921 s Khmer and 0.919 s English. Mean first-token times were 0.444 and 0.506 s. Throughput was approximately 58 tokens/s with 3,178,149,969 resident bytes. No complete echoes or unsupported citations appeared under a null citation instruction. Free-form reliability and human fluency remain unmeasured. Gemma 3 4B and Qwen3 8B were unavailable. Only the installed model was tested. Keep province and tool confirmation explicit.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
