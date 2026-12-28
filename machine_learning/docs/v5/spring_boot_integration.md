# Spring Boot boundary
Keep the existing backend. Authorize the authenticated user's conversation before each call. Ignore caller-supplied service credentials and load the prior context server-side. Java 21 and Spring WebFlux example for an internal client follows.

```java
record Turn(String message, Map<String,Object> context, String language) {}
@JsonIgnoreProperties(ignoreUnknown=true)
record Reply(String answer, String intent, Map<String,Object> context,
             List<String> missing, List<Map<String,Object>> citations) {}
WebClient ai = WebClient.builder().baseUrl(internalUrl + "/api/v5")
    .defaultHeaders(h -> h.setBearerAuth(serviceToken)).build();

Mono<Reply> reply(Turn turn) {
    return ai.post().uri("/chat").bodyValue(turn).retrieve()
        .bodyToMono(Reply.class).timeout(Duration.ofSeconds(120));
}
Flux<ServerSentEvent<String>> stream(Turn turn) {
    return ai.post().uri("/chat/stream").accept(MediaType.TEXT_EVENT_STREAM)
        .bodyValue(turn).retrieve()
        .bodyToFlux(new ParameterizedTypeReference<ServerSentEvent<String>>() {})
        .timeout(Duration.ofSeconds(120));
}
```

Forward SSE events without buffering, retaining JSON encoding. Save context only from a complete reply or result. Propagate the upstream X-Request-ID into sanitized error logs. Map invalid fields to 422, rate limits to 429 with backoff and dependency failures to 503. Avoid automatic replay after a partial stream.

For PostgreSQL use conversations(id uuid primary key, owner_id uuid, context jsonb, version bigint, expires_at timestamptz) and turns(id uuid primary key, conversation_id uuid references conversations, request_id uuid unique, role text, body_ciphertext bytea, citations jsonb, created_at timestamptz). Index owner and expiry. Update version transactionally. Enable owner-scoped row access, encrypt sensitive context and delete expired turns. Example only, no database migration was applied.