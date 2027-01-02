import 'dart:convert';
import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/validation/email_validator.dart';
import '../../../core/validation/phone_validator.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// Set New Password state and reset confirmation.
class ResetPasswordViewModel extends GetxController {
  ResetPasswordViewModel({required this._repository});

  final LoginRepository _repository;

  static const int minPasswordLength = 8;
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
  final RxnString serverErrorMessage = RxnString();

  String _destination = '';
  OtpChannel _channel = OtpChannel.email;
  String _resetId = '';
  String _resetToken = '';

  @override
  void onInit() {
    super.onInit();
    final args = Get.arguments;
    if (args is VerificationRouteArgs) {
      _destination = args.channel == OtpChannel.sms
          ? (args.phone ?? args.destination)
          : args.destination;
      _channel = args.channel;
      _resetId = args.resetId ?? '';
      _resetToken = args.resetToken ?? '';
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
    if (serverErrorMessage.value != null) {
      serverErrorMessage.value = null;
    }
  }

  void onConfirmPasswordChanged(String _) {
    if (confirmPasswordErrorKey.value != null) {
      confirmPasswordErrorKey.value = null;
    }
    if (serverErrorMessage.value != null) {
      serverErrorMessage.value = null;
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
    } else if (newPassword.length < minPasswordLength) {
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

    final target = _destination.trim();
    final isValidTarget = _channel == OtpChannel.sms
        ? PhoneValidator.isValid(target)
        : EmailValidator.isValid(target);
    if (_resetId.isEmpty || _resetToken.isEmpty || !isValidTarget) {
      serverErrorMessage.value = 'reset_password_error_session_expired'.tr;
      return;
    }

    isLoading.value = true;
    serverErrorMessage.value = null;
    try {
      final result = await _repository.resetPassword(
        resetId: _resetId,
        destination: _channel == OtpChannel.sms
            ? PhoneValidator.normalize(target)!
            : target,
        channel: _channel,
        resetToken: _resetToken,
        newPassword: newPasswordController.text,
      );
      if (isClosed) return;

      if (result.success) {
        Get.offAllNamed<void>(AppRoutes.passwordChanged);
      } else {
        serverErrorMessage.value = result.serverMessage ?? result.messageKey.tr;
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
