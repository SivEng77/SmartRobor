package com.smartrobor.backend.admin.service;

import com.smartrobor.backend.admin.dto.AdminPageResponse;
import com.smartrobor.backend.admin.dto.AdminRequests.ChangePasswordRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.CreateUserRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.ModerationDecisionRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateAdminProfileRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserStatusRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertBenchmarkRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertCategoryRequest;
import com.smartrobor.backend.admin.repository.AdminQueryRepository;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AdminService {

    private static final int MAX_PAGE_SIZE = 50;

    private final AdminQueryRepository adminQueryRepository;
    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;

    public AdminService(
            AdminQueryRepository adminQueryRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder
    ) {
        this.adminQueryRepository = adminQueryRepository;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional(readOnly = true)
    public Map<String, Object> getDashboard() {
        return adminQueryRepository.loadDashboardSummary();
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listUsers(
            String search, String role, String status, String language, String sortDir, int page, int size
    ) {
        return adminQueryRepository.listUsers(search, role, status, language, sortDir, Math.max(page, 0), clampSize(size));
    }

    @Transactional
    public UserProfileResponse createUser(CreateUserRequest request) {
        PasswordPolicy.validateForRegistration(request.password());
        String email = request.email().trim().toLowerCase(Locale.ROOT);
        if (userRepository.existsByEmailIgnoreCase(email)) {
            throw new ConflictException("An account with this email already exists");
        }

        User user = new User();
        user.setFullName(request.fullName().trim());
        user.setEmail(email);
        user.setPhone(trimToNull(request.phone()));
        user.setPasswordHash(passwordEncoder.encode(request.password()));
        user.setRole(request.role());
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference(normalizeLanguage(request.languagePreference()));

        User saved = userRepository.saveAndFlush(user);
        return UserProfileResponse.from(saved);
    }

    @Transactional
    public UserProfileResponse updateUser(UUID adminId, UUID userId, UpdateUserRequest request) {
        User target = userRepository.findByIdForUpdate(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User account not found"));

        if (request.role() != null && target.getRole() == UserRole.ADMIN && request.role() != UserRole.ADMIN) {
            long activeAdmins = userRepository.countByRoleAndAccountStatus(UserRole.ADMIN, AccountStatus.ACTIVE);
            if (activeAdmins <= 1 && target.getAccountStatus() == AccountStatus.ACTIVE) {
                throw new ForbiddenException("Cannot remove ADMIN role from the last active administrator");
            }
            if (target.getId().equals(adminId)) {
                throw new ForbiddenException("Administrators cannot downgrade their own role");
            }
        }

        target.setFullName(request.fullName().trim());
        target.setPhone(trimToNull(request.phone()));
        if (request.role() != null) {
            target.setRole(request.role());
        }
        if (request.languagePreference() != null && !request.languagePreference().isBlank()) {
            target.setLanguagePreference(normalizeLanguage(request.languagePreference()));
        }

        return UserProfileResponse.from(userRepository.saveAndFlush(target));
    }

    @Transactional
    public UserProfileResponse updateUserStatus(UUID adminId, UUID userId, UpdateUserStatusRequest request) {
        User target = userRepository.findByIdForUpdate(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User account not found"));

        if (request.accountStatus() == AccountStatus.SUSPENDED) {
            if (target.getId().equals(adminId)) {
                throw new ForbiddenException("Administrators cannot suspend their own account");
            }
            if (target.getRole() == UserRole.ADMIN && target.getAccountStatus() == AccountStatus.ACTIVE) {
                long activeAdmins = userRepository.countByRoleAndAccountStatus(UserRole.ADMIN, AccountStatus.ACTIVE);
                if (activeAdmins <= 1) {
                    throw new ForbiddenException("Cannot suspend the last active administrator account");
                }
            }
            // Bump tokenVersion so pre-suspension JWTs stay revoked after reactivation.
            if (target.getAccountStatus() != AccountStatus.SUSPENDED) {
                target.setTokenVersion(target.getTokenVersion() + 1L);
            }
        }

        target.setAccountStatus(request.accountStatus());
        return UserProfileResponse.from(userRepository.saveAndFlush(target));
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listProjects(
            String search, String province, String status, String entryMode, int page, int size
    ) {
        return adminQueryRepository.listProjects(search, province, status, entryMode, Math.max(page, 0), clampSize(size));
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listBusinessIdeas(
            String search, Boolean selected, String sortDir, int page, int size
    ) {
        return adminQueryRepository.listBusinessIdeas(search, selected, sortDir, Math.max(page, 0), clampSize(size));
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listProviderStores(
            String search, String province, String status, int page, int size
    ) {
        return adminQueryRepository.listProviderStores(search, province, status, Math.max(page, 0), clampSize(size));
    }

    @Transactional
    public Map<String, Object> reviewProviderStore(UUID adminId, UUID storeId, ModerationDecisionRequest request) {
        String decision = request.decision().trim().toUpperCase(Locale.ROOT);
        if (!decision.equals("APPROVED") && !decision.equals("REJECTED")) {
            throw new BadRequestException("Decision must be APPROVED or REJECTED");
        }
        String note = trimToNull(request.moderationNote());
        if (decision.equals("REJECTED") && note == null) {
            throw new BadRequestException("A rejection reason is required");
        }

        int updated = adminQueryRepository.updateStoreModeration(storeId, adminId, decision, note);
        if (updated == 0) {
            throw new ResourceNotFoundException("Provider store not found");
        }
        return Map.of("id", storeId.toString(), "moderationStatus", decision);
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listMarketplaceListings(
            String search, String type, String status, int page, int size
    ) {
        return adminQueryRepository.listMarketplaceListings(search, type, status, Math.max(page, 0), clampSize(size));
    }

    @Transactional
    public Map<String, Object> reviewMarketplaceListing(UUID adminId, UUID listingId, ModerationDecisionRequest request) {
        String decision = request.decision().trim().toUpperCase(Locale.ROOT);
        if (!decision.equals("PUBLISHED") && !decision.equals("REJECTED")) {
            throw new BadRequestException("Decision must be PUBLISHED or REJECTED");
        }
        if (decision.equals("REJECTED") && trimToNull(request.moderationNote()) == null) {
            throw new BadRequestException("A rejection reason is required");
        }

        int updated = adminQueryRepository.updateListingModeration(listingId, adminId, decision);
        if (updated == 0) {
            throw new ResourceNotFoundException("Marketplace listing not found");
        }
        return Map.of("id", listingId.toString(), "publicationStatus", decision);
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listQuotations(
            String search, String status, String project, int page, int size
    ) {
        return adminQueryRepository.listQuotations(search, status, project, Math.max(page, 0), clampSize(size));
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listBenchmarks(
            String search, String province, String type, int page, int size
    ) {
        return adminQueryRepository.listBenchmarks(search, province, type, Math.max(page, 0), clampSize(size));
    }

    @Transactional
    public Map<String, Object> createBenchmark(UUID adminId, UpsertBenchmarkRequest request) {
        validateBenchmark(request);
        UUID id = adminQueryRepository.insertBenchmark(adminId, request);
        return Map.of(
                "id", id.toString(),
                "categoryId", request.categoryId().toString(),
                "itemName", request.itemName().trim()
        );
    }

    @Transactional
    public Map<String, Object> updateBenchmark(UUID adminId, UUID benchmarkId, UpsertBenchmarkRequest request) {
        validateBenchmark(request);
        int updated = adminQueryRepository.updateBenchmark(benchmarkId, adminId, request);
        if (updated == 0) {
            throw new ResourceNotFoundException("Market benchmark not found");
        }
        return Map.of(
                "id", benchmarkId.toString(),
                "categoryId", request.categoryId().toString(),
                "itemName", request.itemName().trim()
        );
    }

    @Transactional(readOnly = true)
    public List<Map<String, Object>> listCategories() {
        return adminQueryRepository.listCategories();
    }

    @Transactional
    public Map<String, Object> createCategory(UpsertCategoryRequest request) {
        validateCategory(request, null);
        UUID id = adminQueryRepository.insertCategory(request);
        return Map.of(
                "id", id.toString(),
                "nameEn", request.nameEn().trim(),
                "nameKm", request.nameKm().trim(),
                "listingType", request.listingType().trim().toUpperCase(Locale.ROOT)
        );
    }

    @Transactional
    public Map<String, Object> updateCategory(UUID categoryId, UpsertCategoryRequest request) {
        validateCategory(request, categoryId);
        int updated = adminQueryRepository.updateCategory(categoryId, request);
        if (updated == 0) {
            throw new ResourceNotFoundException("Product category not found");
        }
        return Map.of(
                "id", categoryId.toString(),
                "nameEn", request.nameEn().trim(),
                "nameKm", request.nameKm().trim(),
                "listingType", request.listingType().trim().toUpperCase(Locale.ROOT)
        );
    }

    @Transactional(readOnly = true)
    public AdminPageResponse<Map<String, Object>> listReports(String search, String type, int page, int size) {
        return adminQueryRepository.listReports(search, type, Math.max(page, 0), clampSize(size));
    }

    @Transactional
    public UserProfileResponse updateOwnProfile(UUID adminId, UpdateAdminProfileRequest request) {
        User admin = userRepository.findByIdForUpdate(adminId)
                .orElseThrow(() -> new ResourceNotFoundException("Administrator account not found"));
        admin.setFullName(request.fullName().trim());
        admin.setPhone(trimToNull(request.phone()));
        admin.setLanguagePreference(normalizeLanguage(request.languagePreference()));
        return UserProfileResponse.from(userRepository.saveAndFlush(admin));
    }

    @Transactional
    public void changeOwnPassword(UUID adminId, ChangePasswordRequest request) {
        User admin = userRepository.findByIdForUpdate(adminId)
                .orElseThrow(() -> new ResourceNotFoundException("Administrator account not found"));

        if (!passwordEncoder.matches(request.currentPassword(), admin.getPasswordHash())) {
            throw new BadRequestException("Current password is incorrect");
        }
        PasswordPolicy.validateForRegistration(request.newPassword());
        admin.setPasswordHash(passwordEncoder.encode(request.newPassword()));
        userRepository.saveAndFlush(admin);
    }

    private void validateBenchmark(UpsertBenchmarkRequest req) {
        if (!adminQueryRepository.existsActiveCategory(req.categoryId())) {
            throw new BadRequestException("Category does not exist or is inactive");
        }
        String type = req.benchmarkType().trim().toUpperCase(Locale.ROOT);
        if (!type.equals("MARKET_PRICE") && !type.equals("REGULATORY_FEE")) {
            throw new BadRequestException("Benchmark type must be MARKET_PRICE or REGULATORY_FEE");
        }
        if (req.minCostUsd().compareTo(req.maxCostUsd()) > 0) {
            throw new BadRequestException("Minimum cost cannot exceed maximum cost");
        }
    }

    private void validateCategory(UpsertCategoryRequest req, UUID selfId) {
        String listingType = req.listingType().trim().toUpperCase(Locale.ROOT);
        if (!listingType.equals("PRODUCT")
                && !listingType.equals("SERVICE")
                && !listingType.equals("RENTAL")) {
            throw new BadRequestException("Listing type must be PRODUCT, SERVICE, or RENTAL");
        }
        if (req.parentId() != null) {
            if (req.parentId().equals(selfId)) {
                throw new BadRequestException("Category cannot be its own parent");
            }
            if (!adminQueryRepository.existsCategory(req.parentId())) {
                throw new BadRequestException("Parent category does not exist");
            }
        }
    }

    private int clampSize(int size) {
        if (size <= 0) return 6;
        return Math.min(size, MAX_PAGE_SIZE);
    }

    private String normalizeLanguage(String lang) {
        if (lang == null || lang.isBlank()) return "km";
        String n = lang.trim().toLowerCase(Locale.ROOT);
        if (!n.equals("km") && !n.equals("en")) {
            throw new BadRequestException("Language preference must be 'km' or 'en'");
        }
        return n;
    }

    private String trimToNull(String val) {
        if (val == null) return null;
        String trimmed = val.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
