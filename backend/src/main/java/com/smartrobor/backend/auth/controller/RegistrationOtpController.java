package com.smartrobor.backend.auth.controller;

import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.service.RegistrationOtpService;
import com.smartrobor.backend.common.api.ApiResponse;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Registration OTP endpoints (kept separate for @WebMvcTest slices). */
@RestController
@RequestMapping("/api/v1/auth/register")
public class RegistrationOtpController {

    private final RegistrationOtpService registrationOtpService;

    public RegistrationOtpController(RegistrationOtpService registrationOtpService) {
        this.registrationOtpService = registrationOtpService;
    }

    @PostMapping("/request-otp")
    public ResponseEntity<ApiResponse<RegisterOtpResponse>> requestOtp(
            @Valid @RequestBody RegisterRequest request
    ) {
        RegisterOtpResponse response = registrationOtpService.requestOtp(request);
        String msg = response.channel() == com.smartrobor.backend.auth.model.OtpChannel.SMS
                ? "Verification code sent to your phone via SMS"
                : "Verification code sent to your email";
        return ResponseEntity.ok(ApiResponse.ok(response, msg));
    }

    @PostMapping("/resend-otp")
    public ResponseEntity<ApiResponse<RegisterOtpResponse>> resendOtp(
            @Valid @RequestBody ResendRegistrationOtpRequest request
    ) {
        RegisterOtpResponse response = registrationOtpService.resendOtp(request);
        String msg = response.channel() == com.smartrobor.backend.auth.model.OtpChannel.SMS
                ? "New verification code sent to your phone via SMS"
                : "New verification code sent to your email";
        return ResponseEntity.ok(ApiResponse.ok(response, msg));
    }

    @PostMapping("/verify-otp")
    public ResponseEntity<ApiResponse<AuthResponse>> verifyOtp(
            @Valid @RequestBody VerifyRegistrationOtpRequest request
    ) {
        AuthResponse response = registrationOtpService.verifyOtp(request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(response, "Account verified and registered successfully"));
    }
}
