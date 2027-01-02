import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/services/auth_session_service.dart';
import '../../../core/validation/email_validator.dart';
import '../../../core/validation/phone_validator.dart';
import '../models/login_request_model.dart';
import '../repositories/login_repository.dart';

/// ViewModel managing Login screen state, focus styling, validation, and actions.
class LoginViewModel extends GetxController {
  LoginViewModel({
    required this._repository,
    required this._preferencesService,
    required this._sessionService,
  });

  final LoginRepository _repository;
  final AppPreferencesService _preferencesService;
  final AuthSessionService _sessionService;

  final TextEditingController identifierController = TextEditingController();
  final TextEditingController passwordController = TextEditingController();
  final FocusNode identifierFocusNode = FocusNode();
  final FocusNode passwordFocusNode = FocusNode();

  final RxBool isIdentifierFocused = false.obs;
  final RxBool isPasswordFocused = false.obs;
  final RxBool obscurePassword = true.obs;
  final RxBool rememberMe = true.obs;
  final RxBool isLoading = false.obs;
  final Rxn<SocialAuthProvider> socialLoadingProvider =
      Rxn<SocialAuthProvider>();
  final RxnString identifierError = RxnString();
  final RxnString passwordError = RxnString();

  bool get isBusy => isLoading.value || socialLoadingProvider.value != null;

  @override
  void onInit() {
    super.onInit();
    rememberMe.value = _preferencesService.rememberMe.value;
    // Prefill valid remembered email or canonical Cambodian phone number.
    final remembered = _preferencesService.rememberedIdentifier.value.trim();
    if (EmailValidator.isValid(remembered) ||
        PhoneValidator.isValid(remembered)) {
      identifierController.text = remembered;
    }

    identifierFocusNode.addListener(_onIdentifierFocusChanged);
    passwordFocusNode.addListener(_onPasswordFocusChanged);
  }

  void _onIdentifierFocusChanged() {
    isIdentifierFocused.value = identifierFocusNode.hasFocus;
  }

  void _onPasswordFocusChanged() {
    isPasswordFocused.value = passwordFocusNode.hasFocus;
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

  void toggleRememberMe() {
    rememberMe.toggle();
  }

  bool validateForm() {
    final identifier = identifierController.text.trim();
    final password = passwordController.text;

    String? nextIdentifierError;
    String? nextPasswordError;

    // Accept either a valid email or a valid Cambodian phone number (verified via PlasGate SMS).
    if (identifier.isEmpty) {
      nextIdentifierError = 'login_error_identifier_required';
    } else if (!EmailValidator.isValid(identifier) &&
        !PhoneValidator.isValid(identifier)) {
      nextIdentifierError = 'login_error_identifier_invalid';
    }

    // Match backend LoginRequest (@NotBlank) without inventing a client minimum
    // length; keep raw untrimmed password bytes for authentication.
    if (password.trim().isEmpty) {
      nextPasswordError = 'login_error_password_required';
    }

    identifierError.value = nextIdentifierError;
    passwordError.value = nextPasswordError;

    return nextIdentifierError == null && nextPasswordError == null;
  }

  Future<void> submitLogin() async {
    if (isBusy) return;
    FocusManager.instance.primaryFocus?.unfocus();

    if (!validateForm()) {
      return;
    }

    final rawIdentifier = identifierController.text.trim();
    final isPhone = PhoneValidator.isValid(rawIdentifier);
    final normalizedIdentifier = isPhone
        ? PhoneValidator.normalize(rawIdentifier)!
        : rawIdentifier;
    isLoading.value = true;
    try {
      final result = await _repository.login(
        LoginRequestModel(
          identifier: normalizedIdentifier,
          password: passwordController.text,
          rememberMe: rememberMe.value,
          isPhone: isPhone,
        ),
      );
      if (isClosed) return;

      if (result.success) {
        final session = result.session;
        if (session == null) {
          _showFeedback(
            'login_error_title'.tr,
            'auth_error_unexpected_response'.tr,
          );
          return;
        }
        _sessionService.saveSession(session);
        _preferencesService.saveRememberedLogin(
          remember: rememberMe.value,
          identifier: rawIdentifier,
        );
        Get.offAllNamed<void>(AppRoutes.home);
      } else {
        _applyServerErrors(result.fieldErrors);
        final message = result.serverMessage ?? result.messageKey.tr;
        _showFeedback('login_error_title'.tr, message);
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
    }
  }

  void _applyServerErrors(Map<String, String>? fieldErrors) {
    if (fieldErrors == null || fieldErrors.isEmpty) return;
    if (fieldErrors.containsKey('email') || fieldErrors.containsKey('phone')) {
      identifierError.value = 'login_error_identifier_invalid';
    }
    if (fieldErrors.containsKey('password')) {
      passwordError.value = 'login_error_password_required';
    }
  }

  Future<void> continueWithSocial(SocialAuthProvider provider) async {
    if (isBusy) return;
    FocusManager.instance.primaryFocus?.unfocus();

    socialLoadingProvider.value = provider;
    try {
      final result = await _repository.loginWithSocial(provider);
      if (isClosed) return;

      if (result.success) {
        // TODO: Navigate to Home route once social auth backend is wired.
        _showFeedback('login_title'.tr, result.messageKey.tr);
      } else {
        _showFeedback('login_error_title'.tr, result.messageKey.tr);
      }
    } finally {
      if (!isClosed) {
        socialLoadingProvider.value = null;
      }
    }
  }

  void onForgotPassword() {
    Get.toNamed<void>(AppRoutes.forgotPassword);
  }

  void onCreateAccount() {
    Get.toNamed<void>(AppRoutes.register);
  }

  void _showFeedback(String title, String message) {
    if (Get.overlayContext == null) return;
    Get.snackbar(
      title,
      message,
      snackPosition: SnackPosition.BOTTOM,
      margin: const EdgeInsets.all(16),
      duration: const Duration(seconds: 2),
    );
  }

  @override
  void onClose() {
    identifierFocusNode
      ..removeListener(_onIdentifierFocusChanged)
      ..dispose();
    passwordFocusNode
      ..removeListener(_onPasswordFocusChanged)
      ..dispose();
    identifierController.dispose();
    passwordController.dispose();
    super.onClose();
  }
}
