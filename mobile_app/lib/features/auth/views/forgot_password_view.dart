import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../repositories/login_repository.dart';
import '../view_models/forgot_password_view_model.dart';
import '../widgets/auth_security_illustrations.dart';
import '../widgets/login_gradient_button.dart';

/// Forgot Password View owning its FocusNode, TextEditingController, and
/// tagged [ForgotPasswordViewModel] so exit transitions stay crash-free.
class ForgotPasswordView extends StatefulWidget {
  const ForgotPasswordView({super.key});

  @override
  State<ForgotPasswordView> createState() => _ForgotPasswordViewState();
}

class _ForgotPasswordViewState extends State<ForgotPasswordView> {
  late final String _controllerTag;
  late final ForgotPasswordViewModel controller;
  late final TextEditingController _identifierController;
  late final FocusNode _identifierFocusNode;
  bool _isIdentifierFocused = false;

  @override
  void initState() {
    super.initState();
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    _controllerTag = 'forgot_password_${identityHashCode(this)}';
    controller = Get.put<ForgotPasswordViewModel>(
      ForgotPasswordViewModel(
        repository: Get.find<LoginRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
      tag: _controllerTag,
      permanent: true,
    );
    _identifierController = TextEditingController();
    _identifierFocusNode = FocusNode()..addListener(_onFocusChanged);
  }

  void _onFocusChanged() {
    if (!mounted) return;
    setState(() => _isIdentifierFocused = _identifierFocusNode.hasFocus);
  }

  void _sendCode() {
    controller.sendCode(_identifierController.text);
  }

  @override
  void dispose() {
    _identifierFocusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    _identifierController.dispose();
    if (Get.isRegistered<ForgotPasswordViewModel>(tag: _controllerTag)) {
      Get.delete<ForgotPasswordViewModel>(tag: _controllerTag, force: true);
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final illustrationHeight = (screenSize.height * 0.30).clamp(160.0, 260.0);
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
                                      'forgot_password_title'.tr,
                                      style: TextStyle(
                                        fontSize: 26,
                                        fontWeight: FontWeight.w800,
                                        color: AppColors.primaryBlue,
                                        height: isKhmer ? 1.42 : 1.25,
                                      ),
                                    ),
                                    const SizedBox(height: 10),
                                    Text(
                                      'forgot_password_subtitle'.tr,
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
                            const SizedBox(height: 28),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 60),
                              duration: const Duration(milliseconds: 360),
                              child: Center(
                                child: ForgotPasswordIllustration(
                                  height: illustrationHeight,
                                ),
                              ),
                            ),
                            const SizedBox(height: 32),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 110),
                              duration: const Duration(milliseconds: 360),
                              child: Obx(() {
                                final isFocused = _isIdentifierFocused;
                                final errorKey =
                                    controller.identifierError.value;
                                final serverError =
                                    controller.serverErrorMessage.value;
                                final displayedError =
                                    serverError ?? errorKey?.tr;
                                final hasError = displayedError != null;

                                return Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    AnimatedContainer(
                                      duration: disableAnimations
                                          ? Duration.zero
                                          : const Duration(milliseconds: 180),
                                      constraints: const BoxConstraints(
                                        minHeight: 54,
                                      ),
                                      decoration: BoxDecoration(
                                        color: AppColors.surfaceWhite,
                                        borderRadius: BorderRadius.circular(16),
                                        border: Border.all(
                                          color: hasError
                                              ? AppColors.errorRed
                                              : isFocused
                                              ? AppColors.inputFocusBorder
                                              : const Color(0xFFD5DFEC),
                                          width: isFocused || hasError
                                              ? 1.4
                                              : 1.1,
                                        ),
                                        boxShadow: isFocused && !hasError
                                            ? const [
                                                BoxShadow(
                                                  color:
                                                      AppColors.inputFocusRing,
                                                  spreadRadius: 3.0,
                                                  blurRadius: 0,
                                                ),
                                              ]
                                            : null,
                                      ),
                                      child: Row(
                                        children: [
                                          const SizedBox(width: 14),
                                          Icon(
                                            Icons.account_circle_outlined,
                                            size: 22,
                                            color: hasError
                                                ? AppColors.errorRed
                                                : AppColors.textSecondary,
                                          ),
                                          const SizedBox(width: 12),
                                          Expanded(
                                            child: TextField(
                                              controller: _identifierController,
                                              focusNode: _identifierFocusNode,
                                              keyboardType: TextInputType.text,
                                              textInputAction:
                                                  TextInputAction.done,
                                              autofillHints: const [
                                                AutofillHints.username,
                                                AutofillHints.email,
                                                AutofillHints.telephoneNumber,
                                              ],
                                              onChanged: controller
                                                  .onIdentifierChanged,
                                              onSubmitted: (_) => _sendCode(),
                                              cursorColor:
                                                  AppColors.primaryBlue,
                                              style: TextStyle(
                                                fontSize: 16,
                                                fontWeight: FontWeight.w400,
                                                color: AppColors.textPrimary,
                                                height: isKhmer ? 1.45 : 1.25,
                                              ),
                                              decoration: InputDecoration(
                                                isDense: true,
                                                hintText:
                                                    'forgot_password_identifier_hint'
                                                        .tr,
                                                hintStyle: TextStyle(
                                                  fontSize: 16,
                                                  fontWeight: FontWeight.w400,
                                                  color:
                                                      AppColors.textSecondary,
                                                  height: isKhmer ? 1.45 : 1.25,
                                                ),
                                                border: InputBorder.none,
                                                enabledBorder: InputBorder.none,
                                                focusedBorder: InputBorder.none,
                                                contentPadding:
                                                    const EdgeInsets.symmetric(
                                                      vertical: 15,
                                                    ),
                                              ),
                                            ),
                                          ),
                                          const SizedBox(width: 14),
                                        ],
                                      ),
                                    ),
                                    if (hasError) ...[
                                      const SizedBox(height: 6),
                                      Padding(
                                        padding: const EdgeInsets.only(left: 4),
                                        child: Text(
                                          displayedError,
                                          style: TextStyle(
                                            fontSize: 13.5,
                                            color: AppColors.errorRed,
                                            height: isKhmer ? 1.45 : 1.3,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ],
                                );
                              }),
                            ),
                            const SizedBox(height: 20),
                            FadeSlideEntrance(
                              delay: const Duration(milliseconds: 160),
                              duration: const Duration(milliseconds: 360),
                              child: Obx(
                                () => LoginGradientButton(
                                  label: 'forgot_password_send_code'.tr,
                                  isLoading: controller.isLoading.value,
                                  onPressed: controller.isLoading.value
                                      ? null
                                      : _sendCode,
                                ),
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
