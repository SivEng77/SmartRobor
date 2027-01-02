package com.smartrobor.backend.auth.controller;

import com.smartrobor.backend.auth.dto.ConfirmPasswordResetRequest;
import com.smartrobor.backend.auth.dto.PasswordResetOtpResponse;
import com.smartrobor.backend.auth.dto.RequestPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.ResendPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpResponse;
import com.smartrobor.backend.auth.service.PasswordResetOtpService;
import com.smartrobor.backend.common.api.ApiResponse;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Password reset OTP endpoints (kept separate for @WebMvcTest slices). */
@RestController
@RequestMapping("/api/v1/auth/password-reset")
public class PasswordResetOtpController {

    private final PasswordResetOtpService passwordResetOtpService;

    public PasswordResetOtpController(PasswordResetOtpService passwordResetOtpService) {
        this.passwordResetOtpService = passwordResetOtpService;
    }

    @PostMapping("/request-otp")
    public ResponseEntity<ApiResponse<PasswordResetOtpResponse>> requestOtp(
            @Valid @RequestBody RequestPasswordResetOtpRequest request
    ) {
        PasswordResetOtpResponse response = passwordResetOtpService.requestOtp(request);
        String msg = response.channel() == com.smartrobor.backend.auth.model.OtpChannel.SMS
                ? "If an account exists for this phone number, a verification code is on its way"
                : "If an account exists for this email, a verification code is on its way";
        return ResponseEntity.ok(ApiResponse.ok(response, msg));
    }

    @PostMapping("/resend-otp")
    public ResponseEntity<ApiResponse<PasswordResetOtpResponse>> resendOtp(
            @Valid @RequestBody ResendPasswordResetOtpRequest request
    ) {
        PasswordResetOtpResponse response = passwordResetOtpService.resendOtp(request);
        String msg = response.channel() == com.smartrobor.backend.auth.model.OtpChannel.SMS
                ? "If an account exists for this phone number, a new verification code is on its way"
                : "If an account exists for this email, a new verification code is on its way";
        return ResponseEntity.ok(ApiResponse.ok(response, msg));
    }

    @PostMapping("/verify-otp")
    public ResponseEntity<ApiResponse<VerifyPasswordResetOtpResponse>> verifyOtp(
            @Valid @RequestBody VerifyPasswordResetOtpRequest request
    ) {
        VerifyPasswordResetOtpResponse response = passwordResetOtpService.verifyOtp(request);
        return ResponseEntity.ok(ApiResponse.ok(response, "Verification code confirmed"));
    }

    @PostMapping("/confirm")
    public ResponseEntity<ApiResponse<Void>> confirmReset(
            @Valid @RequestBody ConfirmPasswordResetRequest request
    ) {
        passwordResetOtpService.confirmReset(request);
        return ResponseEntity.ok(ApiResponse.ok(null, "Password has been reset successfully"));
    }
}
