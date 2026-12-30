package com.smartrobor.backend.ai.controller;

import com.smartrobor.backend.ai.dto.AiConversationResponse;
import com.smartrobor.backend.ai.dto.ChatTurnResponse;
import com.smartrobor.backend.ai.dto.CreateConversationRequest;
import com.smartrobor.backend.ai.dto.NluAnalyzeRequest;
import com.smartrobor.backend.ai.dto.RagSearchRequest;
import com.smartrobor.backend.ai.dto.SendChatMessageRequest;
import com.smartrobor.backend.ai.service.AiAssistantService;
import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.security.AuthenticatedUser;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.databind.JsonNode;

/**
 * V8.0 Bilingual AI Assistant with persistent PostgreSQL conversations,
 * per-conversation isolated FastAPI V7.6 session memory, NLU inspection, and Hybrid RAG search.
 */
@RestController
@RequestMapping("/api/v1/ai")
public class AiAssistantController {

    private final AiAssistantService service;

    public AiAssistantController(AiAssistantService service) {
        this.service = service;
    }

    @PostMapping("/conversations")
    public ResponseEntity<ApiResponse<AiConversationResponse>> createConversation(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @Valid @RequestBody(required = false) CreateConversationRequest request
    ) {
        AiConversationResponse created = service.createConversation(currentUser.id(), request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(created, "AI conversation created successfully"));
    }

    @GetMapping("/conversations")
    public ResponseEntity<ApiResponse<List<AiConversationResponse>>> listConversations(
            @AuthenticationPrincipal AuthenticatedUser currentUser
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listConversations(currentUser.id())));
    }

    @GetMapping("/conversations/{conversationId}")
    public ResponseEntity<ApiResponse<AiConversationResponse>> getConversation(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID conversationId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getConversation(currentUser.id(), conversationId)));
    }

    @DeleteMapping("/conversations/{conversationId}")
    public ResponseEntity<ApiResponse<Void>> deleteConversation(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID conversationId
    ) {
        service.deleteConversation(currentUser.id(), conversationId);
        return ResponseEntity.ok(ApiResponse.ok(null, "AI conversation deleted successfully"));
    }

    @PostMapping("/conversations/{conversationId}/messages")
    public ResponseEntity<ApiResponse<ChatTurnResponse>> sendMessage(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID conversationId,
            @RequestHeader(value = "X-Request-Key", required = false) UUID headerRequestKey,
            @Valid @RequestBody SendChatMessageRequest request
    ) {
        ChatTurnResponse turn = service.sendMessage(currentUser.id(), conversationId, request, headerRequestKey);
        HttpStatus status = turn.idempotentReplay() ? HttpStatus.OK : HttpStatus.CREATED;
        return ResponseEntity.status(status).body(ApiResponse.ok(turn));
    }

    @PostMapping("/nlu/analyze")
    public ResponseEntity<ApiResponse<JsonNode>> analyzeNlu(
            @Valid @RequestBody NluAnalyzeRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.analyzeNlu(request)));
    }

    @PostMapping("/rag/search")
    public ResponseEntity<ApiResponse<JsonNode>> searchRag(
            @Valid @RequestBody RagSearchRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.searchRag(request)));
    }
}
