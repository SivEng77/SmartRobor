import 'dart:async';
import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/services/auth_session_service.dart';
import '../../../core/validation/phone_validator.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// 6-digit OTP verification state (signup & password reset).
class VerificationViewModel extends GetxController {
  VerificationViewModel({
    required this._repository,
    required this._sessionService,
    required this._preferencesService,
  });

  final LoginRepository _repository;
  final AuthSessionService _sessionService;
  final AppPreferencesService _preferencesService;

  static const int codeLength = 6;
  static const int initialExpirySeconds = 180;
  static const int defaultResendCooldownSeconds = 30;

  final TextEditingController codeController = TextEditingController();
  final FocusNode codeFocusNode = FocusNode();

  final RxString destination = ''.obs;
  final Rx<OtpChannel> channel = OtpChannel.email.obs;
  final RxnString phone = RxnString();
  final Rx<VerificationPurpose> purpose = VerificationPurpose.passwordReset.obs;
  final RxnString registrationId = RxnString();
  final RxnString resetId = RxnString();
  final RxString code = ''.obs;
  final RxBool isCodeFocused = false.obs;
  final RxBool isVerifying = false.obs;
  final RxBool isResending = false.obs;
  final RxBool hasError = false.obs;
  final RxnString errorKey = RxnString();
  final RxnString serverErrorMessage = RxnString();
  final RxBool showInfoBanner = false.obs;
  final RxBool isResentTheme = false.obs;
  final RxInt remainingSeconds = initialExpirySeconds.obs;
  final RxInt resendCooldownRemaining = 0.obs;

  int _expirySeconds = initialExpirySeconds;
  int _resendCooldownSeconds = defaultResendCooldownSeconds;
  Timer? _countdownTimer;
  Timer? _resendCooldownTimer;

  bool get isExpired => remainingSeconds.value <= 0;
  bool get isRegistration => purpose.value == VerificationPurpose.registration;
  bool get isSms => channel.value == OtpChannel.sms;

  String get displayTarget {
    if (isSms && (phone.value?.isNotEmpty ?? false)) {
      return PhoneValidator.formatDisplay(phone.value!);
    }
    if (isSms && destination.value.isNotEmpty) {
      return PhoneValidator.formatDisplay(destination.value);
    }
    return destination.value;
  }

  // Read both Rx flags unconditionally so Obx always tracks them.
  bool get isBusy {
    final verifying = isVerifying.value;
    final resending = isResending.value;
    return verifying || resending;
  }

  bool get isResendOnCooldown => resendCooldownRemaining.value > 0;

  bool get canResend {
    final busy = isBusy;
    final cooldown = resendCooldownRemaining.value;
    return !busy && cooldown <= 0;
  }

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
      channel.value = args.channel;
      phone.value = args.phone;
      purpose.value = args.purpose;
      registrationId.value = args.registrationId;
      resetId.value = args.resetId;
      showInfoBanner.value = args.showSentBanner;
      isResentTheme.value = args.showSentBanner;
      _expirySeconds = args.expiresInSeconds > 0
          ? args.expiresInSeconds
          : initialExpirySeconds;
      _resendCooldownSeconds = args.resendCooldownSeconds >= 0
          ? args.resendCooldownSeconds
          : defaultResendCooldownSeconds;
    } else if (args is String) {
      destination.value = args;
      _resendCooldownSeconds = 0;
    } else {
      _resendCooldownSeconds = 0;
    }

    codeFocusNode.addListener(_onFocusChanged);
    _startCountdown(_expirySeconds);
    _startResendCooldown(_resendCooldownSeconds);
  }

  void _onFocusChanged() {
    isCodeFocused.value = codeFocusNode.hasFocus;
  }

  void _startCountdown(int seconds) {
    _countdownTimer?.cancel();
    remainingSeconds.value = seconds;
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

  void _startResendCooldown(int seconds) {
    _resendCooldownTimer?.cancel();
    if (seconds <= 0) {
      resendCooldownRemaining.value = 0;
      return;
    }
    resendCooldownRemaining.value = seconds;
    _resendCooldownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (isClosed) {
        timer.cancel();
        return;
      }
      if (resendCooldownRemaining.value <= 1) {
        resendCooldownRemaining.value = 0;
        timer.cancel();
      } else {
        resendCooldownRemaining.value -= 1;
      }
    });
  }

  void focusOtpInput() {
    if (!codeFocusNode.hasFocus) {
      codeFocusNode.requestFocus();
    }
  }

  void onCodeChanged(String rawValue) {
    if (isBusy) return;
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
      serverErrorMessage.value = null;
    }

    if (clamped.length == codeLength && !isBusy) {
      verifyCode();
    }
  }

  Future<void> verifyCode() async {
    if (isBusy || code.value.length != codeLength) return;

    if (isExpired) {
      hasError.value = true;
      errorKey.value = 'verification_error_expired';
      serverErrorMessage.value = null;
      return;
    }

    FocusManager.instance.primaryFocus?.unfocus();
    final activeId = isRegistration ? registrationId.value : resetId.value;
    if (activeId == null || activeId.isEmpty) {
      hasError.value = true;
      errorKey.value = 'auth_error_unexpected_response';
      serverErrorMessage.value = null;
      return;
    }

    isVerifying.value = true;
    try {
      final targetDestination = isSms
          ? (phone.value ?? destination.value)
          : destination.value;
      final result = isRegistration
          ? await _repository.verifyRegistrationOtp(
              registrationId: activeId,
              destination: targetDestination,
              channel: channel.value,
              code: code.value,
            )
          : await _repository.verifyResetCode(
              resetId: activeId,
              destination: targetDestination,
              channel: channel.value,
              code: code.value,
            );
      if (isClosed) return;

      if (result.success) {
        hasError.value = false;
        errorKey.value = null;
        serverErrorMessage.value = null;
        _countdownTimer?.cancel();
        _resendCooldownTimer?.cancel();

        if (isRegistration) {
          final session = result.session;
          if (session == null) {
            hasError.value = true;
            errorKey.value = 'auth_error_unexpected_response';
            return;
          }
          _sessionService.saveSession(session);
          _preferencesService.saveRememberedLogin(
            remember: true,
            identifier: targetDestination,
          );
          Get.offAllNamed<void>(AppRoutes.home);
        } else {
          final verifiedToken = result.resetToken;
          if (verifiedToken == null || verifiedToken.isEmpty) {
            hasError.value = true;
            errorKey.value = 'auth_error_unexpected_response';
            return;
          }
          Get.offNamed<void>(
            AppRoutes.resetPassword,
            arguments: VerificationRouteArgs(
              destination: isSms
                  ? (phone.value ?? destination.value)
                  : destination.value,
              showSentBanner: false,
              purpose: VerificationPurpose.passwordReset,
              channel: channel.value,
              phone: phone.value,
              resetId: result.resetId ?? activeId,
              resetToken: verifiedToken,
              expiresInSeconds: result.expiresInSeconds ?? 300,
            ),
          );
        }
      } else {
        hasError.value = true;
        errorKey.value = result.messageKey;
        serverErrorMessage.value = result.serverMessage;
      }
    } finally {
      if (!isClosed) {
        isVerifying.value = false;
      }
    }
  }

  Future<void> resendCode() async {
    if (!canResend) return;
    final activeId = isRegistration ? registrationId.value : resetId.value;
    if (activeId == null || activeId.isEmpty) {
      hasError.value = true;
      errorKey.value = 'auth_error_unexpected_response';
      serverErrorMessage.value = null;
      return;
    }

    isResending.value = true;
    try {
      final targetDestination = isSms
          ? (phone.value ?? destination.value)
          : destination.value;
      final result = isRegistration
          ? await _repository.resendRegistrationOtp(
              registrationId: activeId,
              destination: targetDestination,
              channel: channel.value,
            )
          : await _repository.resendPasswordResetCode(
              resetId: activeId,
              email: targetDestination,
              channel: channel.value,
            );
      if (isClosed) return;

      if (!result.success) {
        hasError.value = true;
        errorKey.value = result.messageKey;
        serverErrorMessage.value = result.serverMessage;
        return;
      }

      if (isRegistration &&
          result.registrationId != null &&
          result.registrationId!.isNotEmpty) {
        registrationId.value = result.registrationId;
      }
      if (!isRegistration &&
          result.resetId != null &&
          result.resetId!.isNotEmpty) {
        resetId.value = result.resetId;
      }
      if (result.expiresInSeconds != null && result.expiresInSeconds! > 0) {
        _expirySeconds = result.expiresInSeconds!;
      }
      if (result.resendCooldownSeconds != null &&
          result.resendCooldownSeconds! >= 0) {
        _resendCooldownSeconds = result.resendCooldownSeconds!;
      }

      codeController.clear();
      code.value = '';
      hasError.value = false;
      errorKey.value = null;
      serverErrorMessage.value = null;
      showInfoBanner.value = true;
      isResentTheme.value = true;
      _startCountdown(_expirySeconds);
      _startResendCooldown(_resendCooldownSeconds);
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
    _resendCooldownTimer?.cancel();
    codeFocusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    codeController.dispose();
    super.onClose();
  }
}
