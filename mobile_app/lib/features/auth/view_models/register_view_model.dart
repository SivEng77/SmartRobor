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
class RegisterViewModel extends GetxController {
  RegisterViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final LoginRepository _repository;
  final AppPreferencesService _preferencesService;

  static const int minPasswordLength = 8;
  static const int maxPasswordBytes = 72;

  final TextEditingController fullNameController = TextEditingController();
  final TextEditingController identifierController = TextEditingController();
  final TextEditingController passwordController = TextEditingController();

  final FocusNode fullNameFocusNode = FocusNode();
  final FocusNode identifierFocusNode = FocusNode();
  final FocusNode passwordFocusNode = FocusNode();

  final RxBool isFullNameFocused = false.obs;
  final RxBool isIdentifierFocused = false.obs;
  final RxBool isPasswordFocused = false.obs;
  final RxBool obscurePassword = true.obs;
  final RxBool agreedToTerms = false.obs;
  final RxBool isLoading = false.obs;

  final RxnString fullNameError = RxnString();
  final RxnString identifierError = RxnString();
  final RxnString passwordError = RxnString();
  final RxnString termsError = RxnString();

  @override
  void onInit() {
    super.onInit();
    fullNameFocusNode.addListener(_onFullNameFocusChanged);
    identifierFocusNode.addListener(_onIdentifierFocusChanged);
    passwordFocusNode.addListener(_onPasswordFocusChanged);
  }

  void _onFullNameFocusChanged() {
    isFullNameFocused.value = fullNameFocusNode.hasFocus;
  }

  void _onIdentifierFocusChanged() {
    isIdentifierFocused.value = identifierFocusNode.hasFocus;
  }

  void _onPasswordFocusChanged() {
    isPasswordFocused.value = passwordFocusNode.hasFocus;
  }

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

  bool validateForm() {
    final fullName = fullNameController.text.trim();
    final identifier = identifierController.text.trim();
    final password = passwordController.text;
    final passwordBytes = utf8.encode(password).length;

    String? nextFullNameError;
    String? nextIdentifierError;
    String? nextPasswordError;
    String? nextTermsError;

    if (fullName.isEmpty) {
      nextFullNameError = 'register_error_name_required';
    } else if (fullName.length < 2) {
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

  Future<void> submitRegister() async {
    if (isLoading.value) return;
    FocusManager.instance.primaryFocus?.unfocus();

    if (!validateForm()) {
      return;
    }

    final rawIdentifier = identifierController.text.trim();
    final isPhone = PhoneValidator.isValid(rawIdentifier);
    final channel = isPhone ? OtpChannel.sms : OtpChannel.email;
    final normalizedTarget = isPhone
        ? PhoneValidator.normalize(rawIdentifier)!
        : rawIdentifier.toLowerCase();
    final lang = _preferencesService.languageCode.value == 'km' ? 'km' : 'en';
    isLoading.value = true;
    try {
      final result = await _repository.requestRegistrationOtp(
        RegisterRequestModel(
          fullName: fullNameController.text.trim(),
          identifier: normalizedTarget,
          phone: isPhone ? normalizedTarget : null,
          password: passwordController.text,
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
    Get.offNamed<void>(AppRoutes.login);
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

  @override
  void onClose() {
    fullNameFocusNode
      ..removeListener(_onFullNameFocusChanged)
      ..dispose();
    identifierFocusNode
      ..removeListener(_onIdentifierFocusChanged)
      ..dispose();
    passwordFocusNode
      ..removeListener(_onPasswordFocusChanged)
      ..dispose();
    fullNameController.dispose();
    identifierController.dispose();
    passwordController.dispose();
    super.onClose();
  }
}
