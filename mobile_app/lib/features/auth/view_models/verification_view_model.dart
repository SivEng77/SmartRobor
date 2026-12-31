import 'dart:async';
import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// ViewModel managing the 6-digit OTP Verification screen, countdown timer,
/// error state, resend action, and top "Check your email" banner.
class VerificationViewModel extends GetxController {
  VerificationViewModel({required this._repository});

  final LoginRepository _repository;

  static const int codeLength = 6;
  static const int initialExpirySeconds = 180;

  final TextEditingController codeController = TextEditingController();
  final FocusNode codeFocusNode = FocusNode();

  final RxString destination = ''.obs;
  final RxString code = ''.obs;
  final RxBool isCodeFocused = false.obs;
  final RxBool isVerifying = false.obs;
  final RxBool isResending = false.obs;
  final RxBool hasError = false.obs;
  final RxnString errorKey = RxnString();
  final RxBool showInfoBanner = false.obs;
  final RxBool isResentTheme = false.obs;
  final RxInt remainingSeconds = initialExpirySeconds.obs;

  Timer? _countdownTimer;

  bool get isExpired => remainingSeconds.value <= 0;

  String get formattedRemainingTime {
    final minutes = remainingSeconds.value ~/ 60;
    final seconds = remainingSeconds.value % 60;
    return '$minutes:${seconds.toString().padLeft(2, '0')}';
  }

  @override
  void onInit() {
    super.onInit();
    final args = Get.arguments;
    if (args is VerificationRouteArgs) {
      destination.value = args.destination;
      showInfoBanner.value = args.showSentBanner;
      isResentTheme.value = args.showSentBanner;
    } else if (args is String) {
      destination.value = args;
    }

    codeFocusNode.addListener(_onFocusChanged);
    _startCountdown();
  }

  void _onFocusChanged() {
    isCodeFocused.value = codeFocusNode.hasFocus;
  }

  void _startCountdown() {
    _countdownTimer?.cancel();
    remainingSeconds.value = initialExpirySeconds;
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (isClosed) {
        timer.cancel();
        return;
      }
      if (remainingSeconds.value <= 1) {
        remainingSeconds.value = 0;
        timer.cancel();
      } else {
        remainingSeconds.value -= 1;
      }
    });
  }

  void focusOtpInput() {
    if (!codeFocusNode.hasFocus) {
      codeFocusNode.requestFocus();
    }
  }

  void onCodeChanged(String rawValue) {
    final digitsOnly = rawValue.replaceAll(RegExp(r'[^0-9]'), '');
    final clamped = digitsOnly.length > codeLength
        ? digitsOnly.substring(0, codeLength)
        : digitsOnly;

    if (codeController.text != clamped) {
      codeController.value = TextEditingValue(
        text: clamped,
        selection: TextSelection.collapsed(offset: clamped.length),
      );
    }

    code.value = clamped;
    if (hasError.value) {
      hasError.value = false;
      errorKey.value = null;
    }

    if (clamped.length == codeLength) {
      verifyCode();
    }
  }

  Future<void> verifyCode() async {
    if (isVerifying.value || code.value.length != codeLength) return;

    if (isExpired) {
      hasError.value = true;
      errorKey.value = 'verification_error_expired';
      return;
    }

    FocusManager.instance.primaryFocus?.unfocus();
    isVerifying.value = true;
    try {
      final result = await _repository.verifyResetCode(
        destination: destination.value,
        code: code.value,
      );
      if (isClosed) return;

      if (result.success) {
        hasError.value = false;
        errorKey.value = null;
        _countdownTimer?.cancel();
        Get.offNamed<void>(
          AppRoutes.resetPassword,
          arguments: VerificationRouteArgs(
            destination: destination.value,
            showSentBanner: false,
          ),
        );
      } else {
        hasError.value = true;
        errorKey.value = result.messageKey;
      }
    } finally {
      if (!isClosed) {
        isVerifying.value = false;
      }
    }
  }

  Future<void> resendCode() async {
    if (isResending.value) return;
    isResending.value = true;
    try {
      await _repository.requestPasswordResetCode(destination.value);
      if (isClosed) return;

      codeController.clear();
      code.value = '';
      hasError.value = false;
      errorKey.value = null;
      showInfoBanner.value = true;
      isResentTheme.value = true;
      _startCountdown();
    } finally {
      if (!isClosed) {
        isResending.value = false;
      }
    }
  }

  void dismissBanner() {
    showInfoBanner.value = false;
  }

  void goBack() => Get.back<void>();

  @override
  void onClose() {
    _countdownTimer?.cancel();
    codeFocusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    codeController.dispose();
    super.onClose();
  }
}
