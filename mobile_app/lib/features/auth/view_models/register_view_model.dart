import 'dart:convert';
import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/validation/email_validator.dart';
import '../../../core/validation/phone_validator.dart';
import '../models/forgot_password_models.dart';
import '../models/register_request_model.dart';
import '../repositories/login_repository.dart';

/// Register screen state routing OTP automatically to email or PlasGate SMS
/// based on the single "Email or phone number" input.
/// TextEditingControllers and FocusNodes are owned by RegisterView's State.
class RegisterViewModel extends GetxController {
  RegisterViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final LoginRepository _repository;
  final AppPreferencesService _preferencesService;

  static const int minPasswordLength = 8;
  static const int maxPasswordBytes = 72;

  final RxBool obscurePassword = true.obs;
  final RxBool agreedToTerms = false.obs;
  final RxBool isLoading = false.obs;

  final RxnString fullNameError = RxnString();
  final RxnString identifierError = RxnString();
  final RxnString passwordError = RxnString();
  final RxnString termsError = RxnString();

  void onFullNameChanged(String _) {
    if (fullNameError.value != null) {
      fullNameError.value = null;
    }
  }

  void onIdentifierChanged(String _) {
    if (identifierError.value != null) {
      identifierError.value = null;
    }
  }

  void onPasswordChanged(String _) {
    if (passwordError.value != null) {
      passwordError.value = null;
    }
  }

  void togglePasswordVisibility() {
    obscurePassword.toggle();
  }

  void toggleAgreedToTerms() {
    agreedToTerms.toggle();
    if (agreedToTerms.value && termsError.value != null) {
      termsError.value = null;
    }
  }

  bool validateForm({
    required String fullName,
    required String rawIdentifier,
    required String password,
  }) {
    final trimmedName = fullName.trim();
    final identifier = rawIdentifier.trim();
    final passwordBytes = utf8.encode(password).length;

    String? nextFullNameError;
    String? nextIdentifierError;
    String? nextPasswordError;
    String? nextTermsError;

    if (trimmedName.isEmpty) {
      nextFullNameError = 'register_error_name_required';
    } else if (trimmedName.length < 2) {
      nextFullNameError = 'register_error_name_short';
    }

    if (identifier.isEmpty) {
      nextIdentifierError = 'register_error_identifier_required';
    } else if (!EmailValidator.isValid(identifier) &&
        !PhoneValidator.isValid(identifier)) {
      nextIdentifierError = 'register_error_identifier_invalid';
    }

    if (password.isEmpty) {
      nextPasswordError = 'login_error_password_required';
    } else if (password.length < minPasswordLength) {
      nextPasswordError = 'register_error_password_short';
    } else if (passwordBytes > maxPasswordBytes) {
      nextPasswordError = 'reset_error_password_long';
    }

    if (!agreedToTerms.value) {
      nextTermsError = 'register_error_terms_required';
    }

    fullNameError.value = nextFullNameError;
    identifierError.value = nextIdentifierError;
    passwordError.value = nextPasswordError;
    termsError.value = nextTermsError;

    return nextFullNameError == null &&
        nextIdentifierError == null &&
        nextPasswordError == null &&
        nextTermsError == null;
  }

  Future<void> submitRegister({
    required String fullName,
    required String rawIdentifier,
    required String password,
  }) async {
    if (isLoading.value) return;
    FocusManager.instance.primaryFocus?.unfocus();

    if (!validateForm(
      fullName: fullName,
      rawIdentifier: rawIdentifier,
      password: password,
    )) {
      return;
    }

    final trimmedIdentifier = rawIdentifier.trim();
    final isPhone = PhoneValidator.isValid(trimmedIdentifier);
    final channel = isPhone ? OtpChannel.sms : OtpChannel.email;
    final normalizedTarget = isPhone
        ? PhoneValidator.normalize(trimmedIdentifier)!
        : trimmedIdentifier.toLowerCase();
    final lang = _preferencesService.languageCode.value == 'km' ? 'km' : 'en';
    isLoading.value = true;
    try {
      final result = await _repository.requestRegistrationOtp(
        RegisterRequestModel(
          fullName: fullName.trim(),
          identifier: normalizedTarget,
          phone: isPhone ? normalizedTarget : null,
          password: password,
          agreedToTerms: agreedToTerms.value,
          languagePreference: lang,
          verificationChannel: channel,
        ),
      );
      if (isClosed) return;

      if (result.success) {
        final registrationId = result.registrationId;
        if (registrationId == null || registrationId.isEmpty) {
          _showFeedback(
            'register_error_title'.tr,
            'auth_error_unexpected_response'.tr,
          );
          return;
        }
        final resolvedChannel = result.channel ?? channel;
        final resolvedPhone = resolvedChannel == OtpChannel.sms
            ? (result.phone ?? normalizedTarget)
            : null;
        final resolvedDestination = resolvedChannel == OtpChannel.sms
            ? resolvedPhone!
            : (result.userId ?? normalizedTarget);
        Get.toNamed<void>(
          AppRoutes.verification,
          arguments: VerificationRouteArgs(
            destination: resolvedDestination,
            showSentBanner: true,
            purpose: VerificationPurpose.registration,
            channel: resolvedChannel,
            phone: resolvedPhone,
            registrationId: registrationId,
            expiresInSeconds: result.expiresInSeconds ?? 180,
            resendCooldownSeconds: result.resendCooldownSeconds ?? 30,
          ),
        );
      } else {
        _applyServerErrors(
          result.fieldErrors,
          result.statusCode,
          isPhone: isPhone,
        );
        final message = result.serverMessage ?? result.messageKey.tr;
        _showFeedback('register_error_title'.tr, message);
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
    }
  }

  void _applyServerErrors(
    Map<String, String>? fieldErrors,
    int? statusCode, {
    required bool isPhone,
  }) {
    if (statusCode == 409) {
      identifierError.value = isPhone
          ? 'register_error_phone_exists'
          : 'register_error_email_exists';
      return;
    }
    if (fieldErrors == null || fieldErrors.isEmpty) return;

    if (fieldErrors.containsKey('email') || fieldErrors.containsKey('phone')) {
      identifierError.value = 'register_error_identifier_invalid';
    }
    if (fieldErrors.containsKey('fullName')) {
      fullNameError.value = 'register_error_name_required';
    }
    if (fieldErrors.containsKey('password')) {
      passwordError.value = 'register_error_password_short';
    }
  }

  void onGoToLogin() {
    if (Get.previousRoute == AppRoutes.login) {
      Get.back<void>();
      return;
    }
    // Clear auth stack so returning after Register -> Verification -> Back
    // never pushes a duplicate /login route above an existing one.
    Get.offAllNamed<void>(AppRoutes.login);
  }

  void _showFeedback(String title, String message) {
    if (Get.overlayContext == null) return;
    Get.snackbar(
      title,
      message,
      snackPosition: SnackPosition.BOTTOM,
      margin: const EdgeInsets.all(16),
      duration: const Duration(seconds: 3),
    );
  }
}
