import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/validation/email_validator.dart';
import '../../../core/validation/phone_validator.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// Forgot Password state and OTP request.
class ForgotPasswordViewModel extends GetxController {
  ForgotPasswordViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final LoginRepository _repository;
  final AppPreferencesService _preferencesService;

  final TextEditingController identifierController = TextEditingController();
  final FocusNode identifierFocusNode = FocusNode();

  final RxBool isIdentifierFocused = false.obs;
  final RxBool isLoading = false.obs;
  final RxnString identifierError = RxnString();
  final RxnString serverErrorMessage = RxnString();

  @override
  void onInit() {
    super.onInit();
    identifierFocusNode.addListener(_onFocusChanged);
  }

  void _onFocusChanged() {
    isIdentifierFocused.value = identifierFocusNode.hasFocus;
  }

  void onIdentifierChanged(String _) {
    if (identifierError.value != null) {
      identifierError.value = null;
    }
    if (serverErrorMessage.value != null) {
      serverErrorMessage.value = null;
    }
  }

  bool validateForm() {
    final identifier = identifierController.text.trim();
    if (identifier.isEmpty) {
      identifierError.value = 'login_error_identifier_required';
      return false;
    }
    if (!EmailValidator.isValid(identifier) &&
        !PhoneValidator.isValid(identifier)) {
      identifierError.value = 'login_error_identifier_invalid';
      return false;
    }
    identifierError.value = null;
    return true;
  }

  Future<void> sendCode() async {
    if (isLoading.value) return;
    FocusManager.instance.primaryFocus?.unfocus();

    if (!validateForm()) return;

    final raw = identifierController.text.trim();
    final isSms = PhoneValidator.isValid(raw);
    final channel = isSms ? OtpChannel.sms : OtpChannel.email;
    final target = isSms ? PhoneValidator.normalize(raw)! : raw.toLowerCase();
    final lang = _preferencesService.languageCode.value == 'km' ? 'km' : 'en';
    isLoading.value = true;
    serverErrorMessage.value = null;
    try {
      final result = await _repository.requestPasswordResetCode(
        target,
        channel: channel,
        languagePreference: lang,
      );
      if (isClosed) return;

      if (result.success) {
        final resetId = result.resetId;
        if (resetId == null || resetId.isEmpty) {
          serverErrorMessage.value = 'auth_error_unexpected_response'.tr;
          return;
        }
        final resolvedChannel = result.channel ?? channel;
        Get.toNamed<void>(
          AppRoutes.verification,
          arguments: VerificationRouteArgs(
            destination: resolvedChannel == OtpChannel.sms
                ? (result.phone ?? target)
                : (result.userId ?? target),
            showSentBanner: true,
            purpose: VerificationPurpose.passwordReset,
            channel: resolvedChannel,
            phone: result.phone ?? (isSms ? target : null),
            resetId: resetId,
            expiresInSeconds: result.expiresInSeconds ?? 180,
            resendCooldownSeconds: result.resendCooldownSeconds ?? 30,
          ),
        );
      } else {
        identifierError.value = result.serverMessage == null
            ? result.messageKey
            : null;
        serverErrorMessage.value = result.serverMessage ?? result.messageKey.tr;
      }
    } finally {
      if (!isClosed) {
        isLoading.value = false;
      }
    }
  }

  void goBack() => Get.back<void>();

  @override
  void onClose() {
    identifierFocusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    identifierController.dispose();
    super.onClose();
  }
}
