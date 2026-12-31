import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/services/auth_session_service.dart';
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

  static final RegExp _emailPattern = RegExp(
    r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$',
  );
  static final RegExp _phonePattern = RegExp(r'^\+?[0-9\s\-]{7,15}$');

  bool get isBusy => isLoading.value || socialLoadingProvider.value != null;

  @override
  void onInit() {
    super.onInit();
    rememberMe.value = _preferencesService.rememberMe.value;
    if (_preferencesService.rememberedIdentifier.value.isNotEmpty) {
      identifierController.text =
          _preferencesService.rememberedIdentifier.value;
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

    if (identifier.isEmpty) {
      nextIdentifierError = 'login_error_identifier_required';
    } else if (!_emailPattern.hasMatch(identifier) &&
        !_phonePattern.hasMatch(identifier)) {
      nextIdentifierError = 'login_error_identifier_invalid';
    }

    if (password.isEmpty) {
      nextPasswordError = 'login_error_password_required';
    } else if (password.length < 6) {
      nextPasswordError = 'login_error_password_short';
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

    final identifier = identifierController.text.trim();
    isLoading.value = true;
    try {
      final result = await _repository.login(
        LoginRequestModel(
          identifier: identifier,
          password: passwordController.text,
          rememberMe: rememberMe.value,
        ),
      );
      if (isClosed) return;

      if (result.success) {
        if (result.session != null) {
          _sessionService.saveSession(result.session!);
        }
        _preferencesService.saveRememberedLogin(
          remember: rememberMe.value,
          identifier: identifier,
        );
        Get.offAllNamed<void>(AppRoutes.home);
      } else {
        final message = result.serverMessage ?? result.messageKey.tr;
        _showFeedback('login_error_title'.tr, message);
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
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
