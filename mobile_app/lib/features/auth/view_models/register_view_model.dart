import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../models/register_request_model.dart';
import '../repositories/login_repository.dart';

/// ViewModel managing Create Account / Register screen state and validation.
class RegisterViewModel extends GetxController {
  RegisterViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final LoginRepository _repository;
  final AppPreferencesService _preferencesService;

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

  static final RegExp _emailPattern = RegExp(
    r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$',
  );
  static final RegExp _phonePattern = RegExp(r'^\+?[0-9\s\-]{7,15}$');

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
      nextIdentifierError = 'login_error_identifier_required';
    } else if (!_emailPattern.hasMatch(identifier) &&
        !_phonePattern.hasMatch(identifier)) {
      nextIdentifierError = 'login_error_identifier_invalid';
    }

    if (password.isEmpty) {
      nextPasswordError = 'login_error_password_required';
    } else if (password.length < 8) {
      nextPasswordError = 'register_error_password_short';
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

    final identifier = identifierController.text.trim();
    isLoading.value = true;
    try {
      final result = await _repository.register(
        RegisterRequestModel(
          fullName: fullNameController.text.trim(),
          identifier: identifier,
          password: passwordController.text,
          agreedToTerms: agreedToTerms.value,
        ),
      );
      if (isClosed) return;

      if (result.success) {
        _preferencesService.saveRememberedLogin(
          remember: true,
          identifier: identifier,
        );
        // TODO: Navigate to Home/OTP route once implemented.
        _showFeedback('register_button'.tr, result.messageKey.tr);
      } else {
        _showFeedback('register_error_title'.tr, result.messageKey.tr);
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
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
      duration: const Duration(seconds: 2),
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
