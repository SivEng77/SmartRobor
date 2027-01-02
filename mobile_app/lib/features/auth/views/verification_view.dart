import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/verification_view_model.dart';
import '../widgets/auth_security_illustrations.dart';
import '../widgets/check_email_banner.dart';
import '../widgets/otp_code_input.dart';

/// OTP Verification View covering the default, wrong-code error, and top
/// "Check your email" banner states. Owns its FocusNode and
/// TextEditingController so route exit transitions never use disposed nodes.
class VerificationView extends StatefulWidget {
  const VerificationView({super.key});

  @override
  State<VerificationView> createState() => _VerificationViewState();
}

class _VerificationViewState extends State<VerificationView> {
  // Keep untagged lookup so existing tests using Get.find<VerificationViewModel>() continue working.
  late final VerificationViewModel controller;
  late final TextEditingController _codeController;
  late final FocusNode _codeFocusNode;
  late final Worker _codeSyncWorker;
  bool _isCodeFocused = false;

  @override
  void initState() {
    super.initState();
    controller = Get.find<VerificationViewModel>();
    _codeController = TextEditingController(text: controller.code.value);
    _codeFocusNode = FocusNode()..addListener(_onFocusChanged);
    _codeSyncWorker = ever<String>(controller.code, _syncCodeController);
  }

  void _onFocusChanged() {
    if (!mounted) return;
    setState(() => _isCodeFocused = _codeFocusNode.hasFocus);
  }

  void _syncCodeController(String value) {
    if (!mounted || _codeController.text == value) return;
    _codeController.value = TextEditingValue(
      text: value,
      selection: TextSelection.collapsed(offset: value.length),
    );
  }

  void _handleCodeChanged(String rawValue) {
    controller.onCodeChanged(rawValue);
    _syncCodeController(controller.code.value);
  }

  void _focusOtpInput() {
    if (mounted && !_codeFocusNode.hasFocus) {
      _codeFocusNode.requestFocus();
    }
  }

  @override
  void dispose() {
    _codeSyncWorker.dispose();
    _codeFocusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    _codeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final illustrationHeight = (screenSize.height * 0.30).clamp(150.0, 260.0);
    final isKhmer = Get.locale?.languageCode == 'km';
    final disableAnimations = MediaQuery.disableAnimationsOf(context);

    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Stack(
            children: [
              GestureDetector(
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
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          'verification_title'.tr,
                                          style: TextStyle(
                                            fontSize: 26,
                                            fontWeight: FontWeight.w800,
                                            color: AppColors.primaryBlue,
                                            height: isKhmer ? 1.42 : 1.25,
                                          ),
                                        ),
                                        const SizedBox(height: 10),
                                        Text(
                                          'verification_subtitle'.tr,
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
                                    child: VerificationIllustration(
                                      height: illustrationHeight,
                                    ),
                                  ),
                                ),
                                const SizedBox(height: 28),
                                FadeSlideEntrance(
                                  delay: const Duration(milliseconds: 110),
                                  duration: const Duration(milliseconds: 360),
                                  child: Obx(() {
                                    final target =
                                        controller.displayTarget.isNotEmpty
                                        ? controller.displayTarget
                                        : 'verification_default_target'.tr;
                                    return Text(
                                      'verification_sent_to'.trParams({
                                        'target': target,
                                      }),
                                      textAlign: TextAlign.center,
                                      style: TextStyle(
                                        fontSize: 16.5,
                                        fontWeight: FontWeight.w600,
                                        color: AppColors.primaryBlue,
                                        height: isKhmer ? 1.55 : 1.4,
                                      ),
                                    );
                                  }),
                                ),
                                const SizedBox(height: 22),
                                FadeSlideEntrance(
                                  delay: const Duration(milliseconds: 150),
                                  duration: const Duration(milliseconds: 360),
                                  child: Obx(
                                    () => OtpCodeInput(
                                      controller: _codeController,
                                      focusNode: _codeFocusNode,
                                      code: controller.code.value,
                                      isFocused: _isCodeFocused,
                                      hasError: controller.hasError.value,
                                      onChanged: _handleCodeChanged,
                                      onTap: _focusOtpInput,
                                      length: VerificationViewModel.codeLength,
                                    ),
                                  ),
                                ),
                                const SizedBox(height: 18),
                                Obx(() {
                                  if (controller.isVerifying.value) {
                                    return const Center(
                                      child: SizedBox(
                                        width: 22,
                                        height: 22,
                                        child: CircularProgressIndicator(
                                          strokeWidth: 2.2,
                                          valueColor:
                                              AlwaysStoppedAnimation<Color>(
                                                AppColors.primaryBlue,
                                              ),
                                        ),
                                      ),
                                    );
                                  }

                                  if (controller.hasError.value &&
                                      (controller.serverErrorMessage.value !=
                                              null ||
                                          controller.errorKey.value != null)) {
                                    return Text(
                                      controller.serverErrorMessage.value ??
                                          controller.errorKey.value!.tr,
                                      textAlign: TextAlign.center,
                                      style: TextStyle(
                                        fontSize: 14,
                                        fontWeight: FontWeight.w600,
                                        color: AppColors.errorRed,
                                        height: isKhmer ? 1.45 : 1.3,
                                      ),
                                    );
                                  }

                                  return Center(
                                    child: _ExpiryPill(
                                      text: controller.isExpired
                                          ? 'verification_expired'.tr
                                          : 'verification_expires_in'.trParams({
                                              'time': controller
                                                  .formattedRemainingTime,
                                            }),
                                      isExpired: controller.isExpired,
                                      useBlueStyle:
                                          controller.isResentTheme.value,
                                      isKhmer: isKhmer,
                                    ),
                                  );
                                }),
                                const SizedBox(height: 8),
                                Wrap(
                                  alignment: WrapAlignment.center,
                                  crossAxisAlignment: WrapCrossAlignment.center,
                                  children: [
                                    Text(
                                      'verification_did_not_receive'.tr,
                                      style: TextStyle(
                                        fontSize: 14.5,
                                        fontWeight: FontWeight.w500,
                                        color: AppColors.primaryBlue,
                                        height: isKhmer ? 1.45 : 1.25,
                                      ),
                                    ),
                                    Obx(
                                      () => TextButton(
                                        onPressed: controller.canResend
                                            ? controller.resendCode
                                            : null,
                                        style: TextButton.styleFrom(
                                          foregroundColor: const Color(
                                            0xFFE69D18,
                                          ),
                                          minimumSize: const Size(48, 48),
                                          padding: const EdgeInsets.symmetric(
                                            horizontal: 6,
                                            vertical: 12,
                                          ),
                                          textStyle: const TextStyle(
                                            fontSize: 14.5,
                                            fontWeight: FontWeight.w600,
                                            height: 1.25,
                                          ),
                                        ),
                                        child: Text(
                                          controller.isResendOnCooldown
                                              ? 'verification_send_again_in'
                                                    .trParams({
                                                      'time':
                                                          '${controller.resendCooldownRemaining.value}s',
                                                    })
                                              : 'verification_send_again'.tr,
                                        ),
                                      ),
                                    ),
                                  ],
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
              // Offset below the back-button row so the floating banner never blocks Back taps.
              Positioned(
                top: 60,
                left: 0,
                right: 0,
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 480),
                    child: Padding(
                      padding: EdgeInsets.symmetric(
                        horizontal: horizontalPadding,
                      ),
                      child: Obx(() {
                        final visible = controller.showInfoBanner.value;
                        return IgnorePointer(
                          ignoring: !visible,
                          child: AnimatedSlide(
                            duration: disableAnimations
                                ? Duration.zero
                                : const Duration(milliseconds: 240),
                            curve: Curves.easeOutCubic,
                            offset: visible
                                ? Offset.zero
                                : const Offset(0, -1.2),
                            child: AnimatedOpacity(
                              duration: disableAnimations
                                  ? Duration.zero
                                  : const Duration(milliseconds: 200),
                              opacity: visible ? 1.0 : 0.0,
                              child: CheckEmailBanner(
                                title: controller.isSms
                                    ? 'verification_sms_banner_title'.tr
                                    : 'verification_banner_title'.tr,
                                message: controller.isSms
                                    ? (controller.isRegistration
                                          ? 'verification_sms_register_banner_body'
                                                .tr
                                          : 'verification_sms_banner_body'.tr)
                                    : (controller.isRegistration
                                          ? 'verification_register_banner_body'
                                                .tr
                                          : 'verification_banner_body'.tr),
                                isKhmer: isKhmer,
                                onDismiss: controller.dismissBanner,
                              ),
                            ),
                          ),
                        );
                      }),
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

class _ExpiryPill extends StatelessWidget {
  const _ExpiryPill({
    required this.text,
    required this.isExpired,
    required this.useBlueStyle,
    required this.isKhmer,
  });

  final String text;
  final bool isExpired;
  final bool useBlueStyle;
  final bool isKhmer;

  @override
  Widget build(BuildContext context) {
    final Color backgroundColor;
    final Color foregroundColor;

    if (isExpired) {
      backgroundColor = const Color(0xFFFEE2E2);
      foregroundColor = AppColors.errorRed;
    } else if (useBlueStyle) {
      backgroundColor = const Color(0xFFE0ECFF);
      foregroundColor = AppColors.darkNavy;
    } else {
      backgroundColor = const Color(0xFFDCFCE7);
      foregroundColor = const Color(0xFF15803D);
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 7),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            Icons.schedule_rounded,
            size: 16,
            color: useBlueStyle && !isExpired
                ? AppColors.primaryBlue
                : foregroundColor,
          ),
          const SizedBox(width: 7),
          Flexible(
            child: Text(
              text,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13.5,
                fontWeight: FontWeight.w600,
                color: foregroundColor,
                height: isKhmer ? 1.4 : 1.25,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
