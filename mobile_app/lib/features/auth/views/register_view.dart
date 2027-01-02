import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../repositories/login_repository.dart';
import '../view_models/register_view_model.dart';
import '../widgets/login_gradient_button.dart';
import '../widgets/login_text_field.dart';
import '../widgets/login_wave_header.dart';

/// Create Account / Register View owning its FocusNodes, TextEditingControllers,
/// and tagged [RegisterViewModel] so route exit transitions stay crash-free.
class RegisterView extends StatefulWidget {
  const RegisterView({super.key});

  @override
  State<RegisterView> createState() => _RegisterViewState();
}

class _RegisterViewState extends State<RegisterView> {
  late final String _controllerTag;
  late final RegisterViewModel controller;
  late final TextEditingController _fullNameController;
  late final TextEditingController _identifierController;
  late final TextEditingController _passwordController;
  late final FocusNode _fullNameFocusNode;
  late final FocusNode _identifierFocusNode;
  late final FocusNode _passwordFocusNode;
  bool _isFullNameFocused = false;
  bool _isIdentifierFocused = false;
  bool _isPasswordFocused = false;

  @override
  void initState() {
    super.initState();
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    _controllerTag = 'register_${identityHashCode(this)}';
    controller = Get.put<RegisterViewModel>(
      RegisterViewModel(
        repository: Get.find<LoginRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
      tag: _controllerTag,
      permanent: true,
    );
    _fullNameController = TextEditingController();
    _identifierController = TextEditingController();
    _passwordController = TextEditingController();
    _fullNameFocusNode = FocusNode()..addListener(_onFullNameFocusChanged);
    _identifierFocusNode = FocusNode()..addListener(_onIdentifierFocusChanged);
    _passwordFocusNode = FocusNode()..addListener(_onPasswordFocusChanged);
  }

  void _onFullNameFocusChanged() {
    if (!mounted) return;
    setState(() => _isFullNameFocused = _fullNameFocusNode.hasFocus);
  }

  void _onIdentifierFocusChanged() {
    if (!mounted) return;
    setState(() => _isIdentifierFocused = _identifierFocusNode.hasFocus);
  }

  void _onPasswordFocusChanged() {
    if (!mounted) return;
    setState(() => _isPasswordFocused = _passwordFocusNode.hasFocus);
  }

  void _submitRegister() {
    controller.submitRegister(
      fullName: _fullNameController.text,
      rawIdentifier: _identifierController.text,
      password: _passwordController.text,
    );
  }

  @override
  void dispose() {
    _fullNameFocusNode
      ..removeListener(_onFullNameFocusChanged)
      ..dispose();
    _identifierFocusNode
      ..removeListener(_onIdentifierFocusChanged)
      ..dispose();
    _passwordFocusNode
      ..removeListener(_onPasswordFocusChanged)
      ..dispose();
    _fullNameController.dispose();
    _identifierController.dispose();
    _passwordController.dispose();
    if (Get.isRegistered<RegisterViewModel>(tag: _controllerTag)) {
      Get.delete<RegisterViewModel>(tag: _controllerTag, force: true);
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final headerHeight = (screenSize.height * 0.27).clamp(200.0, 268.0);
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
                      title: 'register_title'.tr,
                      subtitle: 'register_subtitle'.tr,
                      isKhmer: isKhmer,
                      height: headerHeight,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      textAlign: TextAlign.start,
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
                                    label: 'register_name_label'.tr,
                                    hintText: 'register_name_hint'.tr,
                                    controller: _fullNameController,
                                    focusNode: _fullNameFocusNode,
                                    prefixIcon: Icons.person_outline_rounded,
                                    isFocused: _isFullNameFocused,
                                    isKhmer: isKhmer,
                                    errorText:
                                        controller.fullNameError.value?.tr,
                                    keyboardType: TextInputType.name,
                                    textInputAction: TextInputAction.next,
                                    autofillHints: const [AutofillHints.name],
                                    onChanged: controller.onFullNameChanged,
                                    onSubmitted: (_) {
                                      if (mounted) {
                                        _identifierFocusNode.requestFocus();
                                      }
                                    },
                                  ),
                                ),
                              ),
                              const SizedBox(height: 18),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 45),
                                duration: const Duration(milliseconds: 340),
                                child: Obx(
                                  () => LoginTextField(
                                    label: 'register_identifier_label'.tr,
                                    hintText: 'register_identifier_hint'.tr,
                                    controller: _identifierController,
                                    focusNode: _identifierFocusNode,
                                    prefixIcon: Icons.mail_outline_rounded,
                                    isFocused: _isIdentifierFocused,
                                    isKhmer: isKhmer,
                                    errorText:
                                        controller.identifierError.value?.tr,
                                    keyboardType: TextInputType.text,
                                    textInputAction: TextInputAction.next,
                                    autofillHints: const [
                                      AutofillHints.username,
                                      AutofillHints.email,
                                      AutofillHints.telephoneNumber,
                                    ],
                                    onChanged: controller.onIdentifierChanged,
                                    onSubmitted: (_) {
                                      if (mounted) {
                                        _passwordFocusNode.requestFocus();
                                      }
                                    },
                                  ),
                                ),
                              ),
                              const SizedBox(height: 18),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 90),
                                duration: const Duration(milliseconds: 340),
                                child: Obx(
                                  () => LoginTextField(
                                    label: 'login_password_label'.tr,
                                    hintText: 'register_password_hint'.tr,
                                    controller: _passwordController,
                                    focusNode: _passwordFocusNode,
                                    prefixIcon: Icons.lock_outline_rounded,
                                    isFocused: _isPasswordFocused,
                                    isKhmer: isKhmer,
                                    errorText:
                                        controller.passwordError.value?.tr,
                                    obscureText:
                                        controller.obscurePassword.value,
                                    textInputAction: TextInputAction.done,
                                    autofillHints: const [
                                      AutofillHints.newPassword,
                                    ],
                                    onChanged: controller.onPasswordChanged,
                                    onSubmitted: (_) => _submitRegister(),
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
                              const SizedBox(height: 8),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 130),
                                duration: const Duration(milliseconds: 340),
                                child: Obx(
                                  () => _TermsCheckboxRow(
                                    checked: controller.agreedToTerms.value,
                                    label: 'register_terms_label'.tr,
                                    errorText: controller.termsError.value?.tr,
                                    isKhmer: isKhmer,
                                    onTap: controller.toggleAgreedToTerms,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 22),
                              FadeSlideEntrance(
                                delay: const Duration(milliseconds: 170),
                                duration: const Duration(milliseconds: 360),
                                child: Obx(
                                  () => LoginGradientButton(
                                    label: 'register_button'.tr,
                                    isLoading: controller.isLoading.value,
                                    onPressed: controller.isLoading.value
                                        ? null
                                        : _submitRegister,
                                  ),
                                ),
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
                          delay: const Duration(milliseconds: 210),
                          duration: const Duration(milliseconds: 360),
                          child: Wrap(
                            alignment: WrapAlignment.center,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              Text(
                                'register_already_have_account'.tr,
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight: FontWeight.w400,
                                  color: AppColors.textSecondary,
                                  height: isKhmer ? 1.5 : 1.25,
                                ),
                              ),
                              TextButton(
                                onPressed: controller.onGoToLogin,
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
                                child: Text('login_button'.tr),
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

class _TermsCheckboxRow extends StatelessWidget {
  const _TermsCheckboxRow({
    required this.checked,
    required this.label,
    required this.isKhmer,
    required this.onTap,
    this.errorText,
  });

  final bool checked;
  final String label;
  final bool isKhmer;
  final VoidCallback onTap;
  final String? errorText;

  @override
  Widget build(BuildContext context) {
    final hasError = errorText != null && errorText!.isNotEmpty;
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          checked: checked,
          button: true,
          label: label,
          child: InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 48),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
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
                          color: hasError
                              ? AppColors.errorRed
                              : checked
                              ? AppColors.primaryBlue
                              : const Color(0xFF94A3B8),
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
                    Expanded(
                      child: Text(
                        label,
                        style: TextStyle(
                          fontSize: 13.5,
                          fontWeight: FontWeight.w400,
                          color: AppColors.textSecondary,
                          height: isKhmer ? 1.45 : 1.35,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
        if (hasError)
          Padding(
            padding: const EdgeInsets.only(left: 4),
            child: Text(
              errorText!,
              style: TextStyle(
                fontSize: 13.5,
                fontWeight: FontWeight.w400,
                color: AppColors.errorRed,
                height: isKhmer ? 1.45 : 1.3,
              ),
            ),
          ),
      ],
    );
  }
}
