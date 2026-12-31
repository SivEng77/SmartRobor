import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../models/forgot_password_models.dart';
import '../repositories/login_repository.dart';

/// ViewModel for the Forgot Password screen.
class ForgotPasswordViewModel extends GetxController {
  ForgotPasswordViewModel({required this._repository});

  final LoginRepository _repository;

  final TextEditingController identifierController = TextEditingController();
  final FocusNode identifierFocusNode = FocusNode();

  final RxBool isIdentifierFocused = false.obs;
  final RxBool isLoading = false.obs;
  final RxnString identifierError = RxnString();

  static final RegExp _emailPattern = RegExp(
    r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$',
  );
  static final RegExp _phonePattern = RegExp(r'^\+?[0-9\s\-]{7,15}$');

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
  }

  bool validateForm() {
    final identifier = identifierController.text.trim();
    if (identifier.isEmpty) {
      identifierError.value = 'login_error_identifier_required';
      return false;
    }
    if (!_emailPattern.hasMatch(identifier) &&
        !_phonePattern.hasMatch(identifier)) {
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

    final destination = identifierController.text.trim();
    isLoading.value = true;
    try {
      final result = await _repository.requestPasswordResetCode(destination);
      if (isClosed) return;

      if (result.success) {
        Get.toNamed<void>(
          AppRoutes.verification,
          arguments: VerificationRouteArgs(
            destination: destination,
            showSentBanner: true,
          ),
        );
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
