import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../repositories/login_repository.dart';
import '../view_models/reset_password_view_model.dart';
import '../widgets/auth_security_illustrations.dart';
import '../widgets/login_gradient_button.dart';

/// Set New Password View owning its FocusNodes, TextEditingControllers, and
/// tagged [ResetPasswordViewModel] so exit transitions stay crash-free.
class ResetPasswordView extends StatefulWidget {
  const ResetPasswordView({super.key});

  @override
  State<ResetPasswordView> createState() => _ResetPasswordViewState();
}

class _ResetPasswordViewState extends State<ResetPasswordView> {
  late final String _controllerTag;
  late final ResetPasswordViewModel controller;
  late final TextEditingController _newPasswordController;
  late final TextEditingController _confirmPasswordController;
  late final FocusNode _newPasswordFocusNode;
  late final FocusNode _confirmPasswordFocusNode;
  bool _isNewPasswordFocused = false;
  bool _isConfirmPasswordFocused = false;

  @override
  void initState() {
    super.initState();
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    _controllerTag = 'reset_password_${identityHashCode(this)}';
    controller = Get.put<ResetPasswordViewModel>(
      ResetPasswordViewModel(repository: Get.find<LoginRepository>()),
      tag: _controllerTag,
      permanent: true,
    );
    _newPasswordController = TextEditingController();
    _confirmPasswordController = TextEditingController();
    _newPasswordFocusNode = FocusNode()
      ..addListener(_onNewPasswordFocusChanged);
    _confirmPasswordFocusNode = FocusNode()
      ..addListener(_onConfirmPasswordFocusChanged);
  }

  void _onNewPasswordFocusChanged() {
    if (!mounted) return;
    setState(() => _isNewPasswordFocused = _newPasswordFocusNode.hasFocus);
  }

  void _onConfirmPasswordFocusChanged() {
    if (!mounted) return;
    setState(
      () => _isConfirmPasswordFocused = _confirmPasswordFocusNode.hasFocus,
    );
  }

  void _submitResetPassword() {
    controller.submitResetPassword(
      newPassword: _newPasswordController.text,
      confirmPassword: _confirmPasswordController.text,
    );
  }

  @override
  void dispose() {
    _newPasswordFocusNode
      ..removeListener(_onNewPasswordFocusChanged)
      ..dispose();
    _confirmPasswordFocusNode
      ..removeListener(_onConfirmPasswordFocusChanged)
      ..dispose();
    _newPasswordController.dispose();
    _confirmPasswordController.dispose();
    if (Get.isRegistered<ResetPasswordViewModel>(tag: _controllerTag)) {
      Get.delete<ResetPasswordViewModel>(tag: _controllerTag, force: true);
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final illustrationHeight = (screenSize.height * 0.28).clamp(150.0, 240.0);
    final isKhmer = Get.locale?.languageCode == 'km';
    final disableAnimations = MediaQuery.disableAnimationsOf(context);

    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: GestureDetector(
            behavior: HitTestBehavior.translucent,
            onTap: () => FocusScope.of(context).unfocus(),
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 480),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Padding(
                      padding: EdgeInsets.fromLTRB(
                        horizontalPadding - 12,
                        8,
                        horizontalPadding,
                        0,
                      ),
                      child: Align(
                        alignment: Alignment.centerLeft,
                        child: IconButton(
                          tooltip: 'back'.tr,
                          onPressed: controller.goBack,
                          icon: const Icon(
                            Icons.arrow_back_rounded,
                            color: AppColors.darkNavy,
                            size: 24,
                          ),
                        ),
                      ),
                    ),
                    Expanded(
                      child: SingleChildScrollView(
                        keyboardDismissBehavior:
                            ScrollViewKeyboardDismissBehavior.onDrag,
                        padding: EdgeInsets.fromLTRB(
                          horizontalPadding,
                          0,
                          horizontalPadding,
                          24,
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            FadeSlideEntrance(
                              delay: Duration.zero,
                              duration: const Duration(milliseconds: 320),
                              child: Padding(
                                padding: const EdgeInsets.only(left: 16),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'reset_password_title'.tr,
                                      style: TextStyle(
                                        fontSize: 26,
                                        fontWeight: FontWeight.w800,
                                        color: AppColors.primaryBlue,
                                        height: isKhmer ? 1.42 : 1.25,
                                      ),
                                    ),
                                    const SizedBox(height: 10),
                                    Text(
                                      'reset_password_subtitle'.tr,
                                      style: TextStyle(
                                        fontSize: 15.5,
                                        fontWeight: FontWeight.w400,
                                        color: AppColors.textPrimary,
                                        height: isKhmer ? 1.6 : 1.5,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                            const SizedBox(height: 24),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 60),
                              duration: const Duration(milliseconds: 360),
                              child: Center(
                                child: SetNewPasswordIllustration(
                                  height: illustrationHeight,
                                ),
                              ),
                            ),
                            const SizedBox(height: 28),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 110),
                              duration: const Duration(milliseconds: 360),
                              child: Obx(
                                () => _ResetPasswordField(
                                  hintText: 'reset_new_password_hint'.tr,
                                  controller: _newPasswordController,
                                  focusNode: _newPasswordFocusNode,
                                  isFocused: _isNewPasswordFocused,
                                  obscureText:
                                      controller.obscureNewPassword.value,
                                  hasError:
                                      controller.newPasswordErrorKey.value !=
                                      null,
                                  isKhmer: isKhmer,
                                  disableAnimations: disableAnimations,
                                  textInputAction: TextInputAction.next,
                                  onChanged: controller.onNewPasswordChanged,
                                  onSubmitted: (_) {
                                    if (mounted) {
                                      _confirmPasswordFocusNode.requestFocus();
                                    }
                                  },
                                  onToggleObscure:
                                      controller.toggleNewPasswordVisibility,
                                  toggleTooltip:
                                      controller.obscureNewPassword.value
                                      ? 'login_show_password'.tr
                                      : 'login_hide_password'.tr,
                                ),
                              ),
                            ),
                            const SizedBox(height: 16),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 145),
                              duration: const Duration(milliseconds: 360),
                              child: Obx(
                                () => _ResetPasswordField(
                                  hintText: 'reset_confirm_password_hint'.tr,
                                  controller: _confirmPasswordController,
                                  focusNode: _confirmPasswordFocusNode,
                                  isFocused: _isConfirmPasswordFocused,
                                  obscureText:
                                      controller.obscureConfirmPassword.value,
                                  hasError:
                                      controller
                                          .confirmPasswordErrorKey
                                          .value !=
                                      null,
                                  isKhmer: isKhmer,
                                  disableAnimations: disableAnimations,
                                  textInputAction: TextInputAction.done,
                                  onChanged:
                                      controller.onConfirmPasswordChanged,
                                  onSubmitted: (_) => _submitResetPassword(),
                                  onToggleObscure: controller
                                      .toggleConfirmPasswordVisibility,
                                  toggleTooltip:
                                      controller.obscureConfirmPassword.value
                                      ? 'login_show_password'.tr
                                      : 'login_hide_password'.tr,
                                ),
                              ),
                            ),
                            Obx(() {
                              final message =
                                  controller.serverErrorMessage.value ??
                                  controller
                                      .confirmPasswordErrorKey
                                      .value
                                      ?.tr ??
                                  controller.newPasswordErrorKey.value?.tr;
                              if (message == null) {
                                return const SizedBox(height: 28);
                              }
                              return Padding(
                                padding: const EdgeInsets.symmetric(
                                  vertical: 14,
                                ),
                                child: Text(
                                  message,
                                  textAlign: TextAlign.center,
                                  style: TextStyle(
                                    fontSize: 13.5,
                                    fontWeight: FontWeight.w500,
                                    color: AppColors.errorRed,
                                    height: isKhmer ? 1.45 : 1.3,
                                  ),
                                ),
                              );
                            }),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 185),
                              duration: const Duration(milliseconds: 360),
                              child: Obx(
                                () => LoginGradientButton(
                                  label: 'reset_password_button'.tr,
                                  isLoading: controller.isLoading.value,
                                  onPressed: controller.isLoading.value
                                      ? null
                                      : _submitResetPassword,
                                ),
                              ),
                            ),
                            const SizedBox(height: 14),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 215),
                              duration: const Duration(milliseconds: 360),
                              child: OutlinedButton(
                                onPressed: controller.backToSignIn,
                                style: OutlinedButton.styleFrom(
                                  backgroundColor: AppColors.surfaceWhite,
                                  foregroundColor: AppColors.darkNavy,
                                  side: const BorderSide(
                                    color: AppColors.primaryBlue,
                                    width: 1.2,
                                  ),
                                  minimumSize: const Size(double.infinity, 54),
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 20,
                                    vertical: 14,
                                  ),
                                  shape: RoundedRectangleBorder(
                                    borderRadius: BorderRadius.circular(14),
                                  ),
                                  textStyle: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w600,
                                    height: 1.25,
                                  ),
                                ),
                                child: Text('reset_back_to_sign_in'.tr),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ResetPasswordField extends StatelessWidget {
  const _ResetPasswordField({
    required this.hintText,
    required this.controller,
    required this.focusNode,
    required this.isFocused,
    required this.obscureText,
    required this.hasError,
    required this.isKhmer,
    required this.disableAnimations,
    required this.textInputAction,
    required this.onChanged,
    required this.onSubmitted,
    required this.onToggleObscure,
    required this.toggleTooltip,
  });

  final String hintText;
  final TextEditingController controller;
  final FocusNode focusNode;
  final bool isFocused;
  final bool obscureText;
  final bool hasError;
  final bool isKhmer;
  final bool disableAnimations;
  final TextInputAction textInputAction;
  final ValueChanged<String> onChanged;
  final ValueChanged<String> onSubmitted;
  final VoidCallback onToggleObscure;
  final String toggleTooltip;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: disableAnimations
          ? Duration.zero
          : const Duration(milliseconds: 180),
      constraints: const BoxConstraints(minHeight: 54),
      decoration: BoxDecoration(
        color: AppColors.surfaceWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: hasError
              ? AppColors.errorRed
              : isFocused
              ? AppColors.inputFocusBorder
              : const Color(0xFFD5DFEC),
          width: isFocused || hasError ? 1.4 : 1.1,
        ),
        boxShadow: isFocused && !hasError
            ? const [
                BoxShadow(
                  color: AppColors.inputFocusRing,
                  spreadRadius: 3.0,
                  blurRadius: 0,
                ),
              ]
            : null,
      ),
      child: Row(
        children: [
          const SizedBox(width: 18),
          Expanded(
            child: TextField(
              controller: controller,
              focusNode: focusNode,
              obscureText: obscureText,
              textInputAction: textInputAction,
              autofillHints: const [AutofillHints.newPassword],
              onChanged: onChanged,
              onSubmitted: onSubmitted,
              cursorColor: AppColors.primaryBlue,
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w400,
                color: AppColors.textPrimary,
                height: isKhmer ? 1.45 : 1.25,
              ),
              decoration: InputDecoration(
                isDense: true,
                hintText: hintText,
                hintStyle: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w400,
                  color: AppColors.textSecondary,
                  height: isKhmer ? 1.45 : 1.25,
                ),
                border: InputBorder.none,
                enabledBorder: InputBorder.none,
                focusedBorder: InputBorder.none,
                contentPadding: const EdgeInsets.symmetric(vertical: 15),
              ),
            ),
          ),
          IconButton(
            tooltip: toggleTooltip,
            onPressed: onToggleObscure,
            icon: Icon(
              obscureText
                  ? Icons.visibility_off_outlined
                  : Icons.visibility_outlined,
              size: 21,
              color: AppColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}
