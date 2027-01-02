import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/validation/phone_validator.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/home_view_model.dart';

/// Authenticated home screen with /auth/me refresh and sign out.
class HomeView extends GetView<HomeViewModel> {
  const HomeView({super.key});

  @override
  Widget build(BuildContext context) {
    final isKhmer = Get.locale?.languageCode == 'km';

    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Obx(() {
                  final user = controller.userRx.value;
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const SizedBox(height: 16),
                      Container(
                        width: 68,
                        height: 68,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: const Color(0xFFDCFCE7),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: const Icon(
                          Icons.verified_user_rounded,
                          size: 34,
                          color: Color(0xFF15803D),
                        ),
                      ),
                      const SizedBox(height: 20),
                      Text(
                        'home_title'.tr,
                        style: TextStyle(
                          fontSize: 26,
                          fontWeight: FontWeight.w800,
                          color: AppColors.primaryBlue,
                          height: isKhmer ? 1.4 : 1.25,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'home_subtitle'.tr,
                        style: TextStyle(
                          fontSize: 15,
                          color: AppColors.textSecondary,
                          height: isKhmer ? 1.55 : 1.4,
                        ),
                      ),
                      const SizedBox(height: 24),
                      Container(
                        padding: const EdgeInsets.all(20),
                        decoration: BoxDecoration(
                          color: AppColors.surfaceWhite,
                          borderRadius: BorderRadius.circular(18),
                          boxShadow: [
                            BoxShadow(
                              color: AppColors.darkNavy.withValues(alpha: 0.06),
                              blurRadius: 18,
                              offset: const Offset(0, 6),
                            ),
                          ],
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            _InfoRow(
                              label: 'home_label_name'.tr,
                              value: user?.fullName ?? '-',
                              isKhmer: isKhmer,
                            ),
                            if (user?.email != null &&
                                user!.email!.isNotEmpty) ...[
                              const Divider(height: 24),
                              _InfoRow(
                                label: 'home_label_email'.tr,
                                value: user.email!,
                                isKhmer: isKhmer,
                              ),
                            ],
                            if (user?.phone != null &&
                                user!.phone!.isNotEmpty) ...[
                              const Divider(height: 24),
                              _InfoRow(
                                label: user.phoneVerified
                                    ? '${'home_label_phone'.tr} (${'home_phone_verified_tag'.tr})'
                                    : 'home_label_phone'.tr,
                                value: PhoneValidator.formatDisplay(
                                  user.phone!,
                                ),
                                isKhmer: isKhmer,
                              ),
                            ],
                            const Divider(height: 24),
                            _InfoRow(
                              label: 'home_label_role'.tr,
                              value: user?.role ?? '-',
                              isKhmer: isKhmer,
                            ),
                            const Divider(height: 24),
                            _InfoRow(
                              label: 'home_label_status'.tr,
                              value: user?.accountStatus ?? '-',
                              isKhmer: isKhmer,
                            ),
                          ],
                        ),
                      ),
                      if (controller.statusMessage.value != null) ...[
                        const SizedBox(height: 14),
                        Text(
                          controller.statusMessage.value!,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w500,
                            color: AppColors.primaryBlue,
                            height: isKhmer ? 1.45 : 1.3,
                          ),
                        ),
                      ],
                      const SizedBox(height: 24),
                      FilledButton.icon(
                        onPressed: controller.isRefreshing.value
                            ? null
                            : controller.refreshProfile,
                        icon: controller.isRefreshing.value
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                    AppColors.surfaceWhite,
                                  ),
                                ),
                              )
                            : const Icon(Icons.refresh_rounded),
                        label: Text('home_refresh_profile'.tr),
                      ),
                      const SizedBox(height: 12),
                      OutlinedButton.icon(
                        onPressed: controller.signOut,
                        style: OutlinedButton.styleFrom(
                          minimumSize: const Size(0, 54),
                          foregroundColor: AppColors.errorRed,
                          side: const BorderSide(color: AppColors.errorRed),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(14),
                          ),
                        ),
                        icon: const Icon(Icons.logout_rounded),
                        label: Text('home_sign_out'.tr),
                      ),
                    ],
                  );
                }),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({
    required this.label,
    required this.value,
    required this.isKhmer,
  });

  final String label;
  final String value;
  final bool isKhmer;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w600,
            color: AppColors.textSecondary,
            height: isKhmer ? 1.4 : 1.25,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: TextStyle(
            fontSize: 15.5,
            fontWeight: FontWeight.w700,
            color: AppColors.darkNavy,
            height: isKhmer ? 1.45 : 1.3,
          ),
        ),
      ],
    );
  }
}
