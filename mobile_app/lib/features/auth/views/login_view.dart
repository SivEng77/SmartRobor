import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../models/login_request_model.dart';
import '../view_models/login_view_model.dart';
import '../widgets/login_gradient_button.dart';
import '../widgets/login_text_field.dart';
import '../widgets/login_wave_header.dart';
import '../widgets/social_login_button.dart';

/// Login View observing [LoginViewModel] via GetX.
class LoginView extends GetView<LoginViewModel> {
  const LoginView({super.key});

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final headerHeight = (screenSize.height * 0.285).clamp(200.0, 280.0);
    final isKhmer = Get.locale?.languageCode == 'km';

    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light,
      child: Scaffold(
        backgroundColor: AppColors.surfaceWhite,
        body: GestureDetector(
          behavior: HitTestBehavior.translucent,
          onTap: () => FocusScope.of(context).unfocus(),
          child: CustomScrollView(
            keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
            slivers: [
              SliverToBoxAdapter(
                child: Column(
                  children: [
                    LoginWaveHeader(
                      title: 'login_title'.tr,
                      subtitle: 'login_subtitle'.tr,
                      isKhmer: isKhmer,
                      height: headerHeight,
                    ),
                    Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 480),
                        child: Padding(
                          padding: EdgeInsets.fromLTRB(
                            horizontalPadding,
                            18,
                            horizontalPadding,
                            0,
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              FadeSlideEntrance(
                                delay: Duration.zero,
                                duration: const Duration(milliseconds: 340),
                                child: Obx(
                                  () => LoginTextField(
                                    label: 'login_identifier_label'.tr,
                                    hintText: 'login_identifier_hint'.tr,
                                    controller:
                                        controller.identifierController,
                                    focusNode: controller.identifierFocusNode,
                                    prefixIcon: Icons.mail_outline_rounded,
                                    isFocused:
                                        controller.isIdentifierFocused.value,
                                    isKhmer: isKhmer,
                                    errorText:
                                        controller.identifierError.value?.tr,
                                    keyboardType: TextInputType.emailAddress,
                                    textInputAction: TextInputAction.next,
                                    autofillHints: const [
                                      AutofillHints.username,
                                      AutofillHints.email,
                                      AutofillHints.telephoneNumber,
                                    ],
                                    onChanged: controller.onIdentifierChanged,
                                    onSubmitted: (_) => controller
                                        .passwordFocusNode
                                        .requestFocus(),
                                  ),
                                ),
                              ),
                              const SizedBox(height: 18),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 50),
                                duration: const Duration(milliseconds: 340),
                                child: Obx(
                                  () => LoginTextField(
                                    label: 'login_password_label'.tr,
                                    hintText: 'login_password_hint'.tr,
                                    controller: controller.passwordController,
                                    focusNode: controller.passwordFocusNode,
                                    prefixIcon: Icons.lock_outline_rounded,
                                    isFocused:
                                        controller.isPasswordFocused.value,
                                    isKhmer: isKhmer,
                                    errorText:
                                        controller.passwordError.value?.tr,
                                    obscureText:
                                        controller.obscurePassword.value,
                                    textInputAction: TextInputAction.done,
                                    autofillHints: const [
                                      AutofillHints.password,
                                    ],
                                    onChanged: controller.onPasswordChanged,
                                    onSubmitted: (_) =>
                                        controller.submitLogin(),
                                    suffix: IconButton(
                                      tooltip: controller.obscurePassword.value
                                          ? 'login_show_password'.tr
                                          : 'login_hide_password'.tr,
                                      onPressed:
                                          controller.togglePasswordVisibility,
                                      icon: Icon(
                                        controller.obscurePassword.value
                                            ? Icons.visibility_outlined
                                            : Icons.visibility_off_outlined,
                                        size: 20,
                                        color: AppColors.textSecondary,
                                      ),
                                    ),
                                  ),
                                ),
                              ),
                              const SizedBox(height: 6),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 90),
                                duration: const Duration(milliseconds: 340),
                                child: Wrap(
                                  alignment: WrapAlignment.spaceBetween,
                                  crossAxisAlignment: WrapCrossAlignment.center,
                                  spacing: 8,
                                  children: [
                                    Obx(
                                      () => _RememberMeToggle(
                                        checked: controller.rememberMe.value,
                                        label: 'login_remember_me'.tr,
                                        isKhmer: isKhmer,
                                        onTap: controller.toggleRememberMe,
                                      ),
                                    ),
                                    TextButton(
                                      onPressed: controller.onForgotPassword,
                                      style: TextButton.styleFrom(
                                        minimumSize: const Size(48, 48),
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 6,
                                          vertical: 12,
                                        ),
                                        textStyle: const TextStyle(
                                          fontSize: 13.5,
                                          fontWeight: FontWeight.w700,
                                          height: 1.25,
                                        ),
                                      ),
                                      child: Text('login_forgot_password'.tr),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(height: 12),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 130),
                                duration: const Duration(milliseconds: 360),
                                child: Obx(
                                  () => LoginGradientButton(
                                    label: 'login_button'.tr,
                                    isLoading: controller.isLoading.value,
                                    onPressed: controller.isBusy
                                        ? null
                                        : controller.submitLogin,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 22),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 165),
                                duration: const Duration(milliseconds: 360),
                                child: _OrContinueDivider(
                                  label: 'login_or_continue_with'.tr,
                                  isKhmer: isKhmer,
                                ),
                              ),
                              const SizedBox(height: 20),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 200),
                                duration: const Duration(milliseconds: 360),
                                child: Obx(() {
                                  final activeProvider =
                                      controller.socialLoadingProvider.value;
                                  return Row(
                                    children: [
                                      Expanded(
                                        child: SocialLoginButton(
                                          provider: SocialAuthProvider.google,
                                          label: 'login_google'.tr,
                                          isLoading:
                                              activeProvider ==
                                              SocialAuthProvider.google,
                                          onPressed: controller.isBusy
                                              ? null
                                              : () => controller
                                                    .continueWithSocial(
                                                      SocialAuthProvider.google,
                                                    ),
                                        ),
                                      ),
                                      const SizedBox(width: 14),
                                      Expanded(
                                        child: SocialLoginButton(
                                          provider: SocialAuthProvider.telegram,
                                          label: 'login_telegram'.tr,
                                          isLoading:
                                              activeProvider ==
                                              SocialAuthProvider.telegram,
                                          onPressed: controller.isBusy
                                              ? null
                                              : () => controller
                                                    .continueWithSocial(
                                                      SocialAuthProvider
                                                          .telegram,
                                                    ),
                                        ),
                                      ),
                                    ],
                                  );
                                }),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              SliverFillRemaining(
                hasScrollBody: false,
                child: SafeArea(
                  top: false,
                  child: Align(
                    alignment: Alignment.bottomCenter,
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 480),
                      child: Padding(
                        padding: EdgeInsets.fromLTRB(
                          horizontalPadding,
                          24,
                          horizontalPadding,
                          20,
                        ),
                        child: FadeSlideEntrance(
                          delay: const Duration(milliseconds: 230),
                          duration: const Duration(milliseconds: 360),
                          child: Wrap(
                            alignment: WrapAlignment.center,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              Text(
                                'login_new_to_app'.tr,
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight: FontWeight.w400,
                                  color: AppColors.textSecondary,
                                  height: isKhmer ? 1.5 : 1.25,
                                ),
                              ),
                              TextButton(
                                onPressed: controller.onCreateAccount,
                                style: TextButton.styleFrom(
                                  minimumSize: const Size(48, 48),
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 6,
                                    vertical: 12,
                                  ),
                                  textStyle: const TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.w700,
                                    height: 1.25,
                                  ),
                                ),
                                child: Text('login_create_account'.tr),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RememberMeToggle extends StatelessWidget {
  const _RememberMeToggle({
    required this.checked,
    required this.label,
    required this.isKhmer,
    required this.onTap,
  });

  final bool checked;
  final String label;
  final bool isKhmer;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    return Semantics(
      checked: checked,
      button: true,
      label: label,
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 48),
          child: Padding(
            padding: const EdgeInsets.only(right: 6),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                AnimatedContainer(
                  duration: disableAnimations
                      ? Duration.zero
                      : const Duration(milliseconds: 160),
                  width: 20,
                  height: 20,
                  decoration: BoxDecoration(
                    color: checked
                        ? AppColors.primaryBlue
                        : AppColors.surfaceWhite,
                    borderRadius: BorderRadius.circular(5),
                    border: Border.all(
                      color: checked
                          ? AppColors.primaryBlue
                          : const Color(0xFFCBD5E1),
                      width: 1.5,
                    ),
                  ),
                  child: checked
                      ? const Icon(
                          Icons.check_rounded,
                          size: 15,
                          color: AppColors.surfaceWhite,
                        )
                      : null,
                ),
                const SizedBox(width: 10),
                Flexible(
                  child: Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w400,
                      color: AppColors.textSecondary,
                      height: isKhmer ? 1.4 : 1.25,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _OrContinueDivider extends StatelessWidget {
  const _OrContinueDivider({required this.label, required this.isKhmer});

  final String label;
  final bool isKhmer;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        const Expanded(
          child: Divider(
            height: 1,
            thickness: 1,
            color: AppColors.cardBorder,
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          child: Text(
            label,
            style: TextStyle(
              fontSize: 13.5,
              fontWeight: FontWeight.w400,
              color: AppColors.textSecondary,
              height: isKhmer ? 1.45 : 1.25,
            ),
          ),
        ),
        const Expanded(
          child: Divider(
            height: 1,
            thickness: 1,
            color: AppColors.cardBorder,
          ),
        ),
      ],
    );
  }
}
