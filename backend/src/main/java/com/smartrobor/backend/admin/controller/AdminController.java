package com.smartrobor.backend.admin.controller;

import com.smartrobor.backend.admin.dto.AdminPageResponse;
import com.smartrobor.backend.admin.dto.AdminRequests.ChangePasswordRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.CreateUserRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.ModerationDecisionRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateAdminProfileRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserStatusRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertBenchmarkRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertCategoryRequest;
import com.smartrobor.backend.admin.service.AdminService;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.security.AuthenticatedUser;
import jakarta.validation.Valid;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * SmartRobor Admin Dashboard REST API.
 * Protected at both HTTP filter chain and method security layers for ADMIN role only.
 */
@RestController
@RequestMapping("/api/v1/admin")
@PreAuthorize("hasRole('ADMIN')")
public class AdminController {

    private final AdminService adminService;

    public AdminController(AdminService adminService) {
        this.adminService = adminService;
    }

    @GetMapping("/dashboard")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getDashboard() {
        return ResponseEntity.ok(ApiResponse.ok(adminService.getDashboard()));
    }

    @GetMapping("/users")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listUsers(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String role,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String language,
            @RequestParam(defaultValue = "createdAt,desc") String sort,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        String sortDir = sort.toLowerCase().endsWith(",asc") ? "asc" : "desc";
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listUsers(search, role, status, language, sortDir, page, size))
        );
    }

    @PostMapping("/users")
    public ResponseEntity<ApiResponse<UserProfileResponse>> createUser(
            @Valid @RequestBody CreateUserRequest request
    ) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(adminService.createUser(request), "User created successfully"));
    }

    @PatchMapping("/users/{userId}")
    public ResponseEntity<ApiResponse<UserProfileResponse>> updateUser(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @PathVariable UUID userId,
            @Valid @RequestBody UpdateUserRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.updateUser(currentAdmin.id(), userId, request), "User updated successfully")
        );
    }

    @PatchMapping("/users/{userId}/status")
    public ResponseEntity<ApiResponse<UserProfileResponse>> updateUserStatus(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @PathVariable UUID userId,
            @Valid @RequestBody UpdateUserStatusRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(
                        adminService.updateUserStatus(currentAdmin.id(), userId, request),
                        "Account status updated successfully"
                )
        );
    }

    @GetMapping("/projects")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listProjects(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String province,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String entryMode,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listProjects(search, province, status, entryMode, page, size))
        );
    }

    @GetMapping("/business-ideas")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listIdeas(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) Boolean selected,
            @RequestParam(defaultValue = "createdAt,desc") String sort,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "5") int size
    ) {
        String sortDir = sort.toLowerCase().endsWith(",asc") ? "asc" : "desc";
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listBusinessIdeas(search, selected, sortDir, page, size))
        );
    }

    @GetMapping("/provider-stores")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listStores(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String province,
            @RequestParam(required = false) String status,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listProviderStores(search, province, status, page, size))
        );
    }

    @PatchMapping("/provider-stores/{storeId}/review")
    public ResponseEntity<ApiResponse<Map<String, Object>>> reviewStore(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @PathVariable UUID storeId,
            @Valid @RequestBody ModerationDecisionRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(
                        adminService.reviewProviderStore(currentAdmin.id(), storeId, request),
                        "Provider store moderation saved"
                )
        );
    }

    @GetMapping("/listings")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listListings(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String type,
            @RequestParam(required = false) String status,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listMarketplaceListings(search, type, status, page, size))
        );
    }

    @PatchMapping("/listings/{listingId}/review")
    public ResponseEntity<ApiResponse<Map<String, Object>>> reviewListing(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @PathVariable UUID listingId,
            @Valid @RequestBody ModerationDecisionRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(
                        adminService.reviewMarketplaceListing(currentAdmin.id(), listingId, request),
                        "Marketplace listing moderation saved"
                )
        );
    }

    @GetMapping("/quotations")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listQuotations(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String project,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listQuotations(search, status, project, page, size))
        );
    }

    @GetMapping("/benchmarks")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listBenchmarks(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String province,
            @RequestParam(required = false) String type,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listBenchmarks(search, province, type, page, size))
        );
    }

    @PostMapping("/benchmarks")
    public ResponseEntity<ApiResponse<Map<String, Object>>> createBenchmark(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @Valid @RequestBody UpsertBenchmarkRequest request
    ) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(adminService.createBenchmark(currentAdmin.id(), request), "Benchmark created"));
    }

    @PatchMapping("/benchmarks/{benchmarkId}")
    public ResponseEntity<ApiResponse<Map<String, Object>>> updateBenchmark(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @PathVariable UUID benchmarkId,
            @Valid @RequestBody UpsertBenchmarkRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(
                        adminService.updateBenchmark(currentAdmin.id(), benchmarkId, request),
                        "Benchmark updated"
                )
        );
    }

    @GetMapping("/categories")
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> listCategories() {
        return ResponseEntity.ok(ApiResponse.ok(adminService.listCategories()));
    }

    @PostMapping("/categories")
    public ResponseEntity<ApiResponse<Map<String, Object>>> createCategory(
            @Valid @RequestBody UpsertCategoryRequest request
    ) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(adminService.createCategory(request), "Category created"));
    }

    @PatchMapping("/categories/{categoryId}")
    public ResponseEntity<ApiResponse<Map<String, Object>>> updateCategory(
            @PathVariable UUID categoryId,
            @Valid @RequestBody UpsertCategoryRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.updateCategory(categoryId, request), "Category updated")
        );
    }

    @GetMapping("/reports")
    public ResponseEntity<ApiResponse<AdminPageResponse<Map<String, Object>>>> listReports(
            @RequestParam(required = false) String search,
            @RequestParam(required = false) String type,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "6") int size
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.listReports(search, type, page, size))
        );
    }

    @PatchMapping("/profile")
    public ResponseEntity<ApiResponse<UserProfileResponse>> updateProfile(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @Valid @RequestBody UpdateAdminProfileRequest request
    ) {
        return ResponseEntity.ok(
                ApiResponse.ok(adminService.updateOwnProfile(currentAdmin.id(), request), "Profile updated")
        );
    }

    @PostMapping("/profile/password")
    public ResponseEntity<ApiResponse<Void>> changePassword(
            @AuthenticationPrincipal AuthenticatedUser currentAdmin,
            @Valid @RequestBody ChangePasswordRequest request
    ) {
        adminService.changeOwnPassword(currentAdmin.id(), request);
        return ResponseEntity.ok(ApiResponse.ok(null, "Password changed successfully"));
    }
}
