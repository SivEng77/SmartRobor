import 'dart:convert';
import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// ViewModel managing the Set New Password screen state, validation, and submit.
class ResetPasswordViewModel extends GetxController {
  ResetPasswordViewModel({required this._repository});

  final LoginRepository _repository;

  static const int minPasswordBytes = 8;
  static const int maxPasswordBytes = 72;

  final TextEditingController newPasswordController = TextEditingController();
  final TextEditingController confirmPasswordController =
      TextEditingController();
  final FocusNode newPasswordFocusNode = FocusNode();
  final FocusNode confirmPasswordFocusNode = FocusNode();

  final RxBool isNewPasswordFocused = false.obs;
  final RxBool isConfirmPasswordFocused = false.obs;
  final RxBool obscureNewPassword = true.obs;
  final RxBool obscureConfirmPassword = true.obs;
  final RxBool isLoading = false.obs;

  final RxnString newPasswordErrorKey = RxnString();
  final RxnString confirmPasswordErrorKey = RxnString();

  String _destination = '';

  @override
  void onInit() {
    super.onInit();
    final args = Get.arguments;
    if (args is VerificationRouteArgs) {
      _destination = args.destination;
    } else if (args is String) {
      _destination = args;
    }

    newPasswordFocusNode.addListener(_onNewPasswordFocusChanged);
    confirmPasswordFocusNode.addListener(_onConfirmPasswordFocusChanged);
  }

  void _onNewPasswordFocusChanged() {
    isNewPasswordFocused.value = newPasswordFocusNode.hasFocus;
  }

  void _onConfirmPasswordFocusChanged() {
    isConfirmPasswordFocused.value = confirmPasswordFocusNode.hasFocus;
  }

  void onNewPasswordChanged(String _) {
    if (newPasswordErrorKey.value != null) {
      newPasswordErrorKey.value = null;
    }
    if (confirmPasswordErrorKey.value != null) {
      confirmPasswordErrorKey.value = null;
    }
  }

  void onConfirmPasswordChanged(String _) {
    if (confirmPasswordErrorKey.value != null) {
      confirmPasswordErrorKey.value = null;
    }
  }

  void toggleNewPasswordVisibility() => obscureNewPassword.toggle();
  void toggleConfirmPasswordVisibility() => obscureConfirmPassword.toggle();

  bool validateForm() {
    final newPassword = newPasswordController.text;
    final confirmPassword = confirmPasswordController.text;
    final byteLength = utf8.encode(newPassword).length;

    String? nextNewError;
    String? nextConfirmError;

    if (newPassword.isEmpty) {
      nextNewError = 'reset_error_password_required';
    } else if (byteLength < minPasswordBytes) {
      nextNewError = 'register_error_password_short';
    } else if (byteLength > maxPasswordBytes) {
      nextNewError = 'reset_error_password_long';
    }

    if (confirmPassword.isEmpty) {
      nextConfirmError = 'reset_error_confirm_required';
    } else if (newPassword != confirmPassword) {
      nextConfirmError = 'reset_error_password_mismatch';
    }

    newPasswordErrorKey.value = nextNewError;
    confirmPasswordErrorKey.value = nextConfirmError;

    return nextNewError == null && nextConfirmError == null;
  }

  Future<void> submitResetPassword() async {
    if (isLoading.value) return;
    FocusManager.instance.primaryFocus?.unfocus();

    if (!validateForm()) return;

    isLoading.value = true;
    try {
      final result = await _repository.resetPassword(
        destination: _destination,
        newPassword: newPasswordController.text,
      );
      if (isClosed) return;

      if (result.success) {
        Get.offAllNamed<void>(AppRoutes.passwordChanged);
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
    }
  }

  void backToSignIn() => Get.offAllNamed<void>(AppRoutes.login);

  void goBack() => Get.back<void>();

  @override
  void onClose() {
    newPasswordFocusNode
      ..removeListener(_onNewPasswordFocusChanged)
      ..dispose();
    confirmPasswordFocusNode
      ..removeListener(_onConfirmPasswordFocusChanged)
      ..dispose();
    newPasswordController.dispose();
    confirmPasswordController.dispose();
    super.onClose();
  }
}
