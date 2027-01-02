import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../view_models/home_view_model.dart';
import '../widgets/home_ai_banner.dart';
import '../widgets/home_bottom_nav.dart';
import '../widgets/home_business_card.dart';
import '../widgets/home_business_tools.dart';
import '../widgets/home_header_bar.dart';

/// Home dashboard screen observing [HomeViewModel] via GetX.
class HomeView extends GetView<HomeViewModel> {
  const HomeView({super.key});

  @override
  Widget build(BuildContext context) {
    const horizontalPadding = 21.0;
    final isKhmer = Get.locale?.languageCode == 'km';
    final disableAnimations = MediaQuery.disableAnimationsOf(context);

    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.dark,
      child: Scaffold(
        extendBody: true,
        backgroundColor: const Color(0xFFF5F8FD),
        body: Stack(
          children: [
            Container(
              decoration: const BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    Color(0xFFFFFFFF),
                    Color(0xFFF7FAFF),
                    Color(0xFFF1F5FC),
                  ],
                  stops: [0.0, 0.42, 1.0],
                ),
              ),
              child: SafeArea(
                bottom: false,
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 480),
                    child: SingleChildScrollView(
                      padding: const EdgeInsets.fromLTRB(
                        horizontalPadding,
                        12,
                        horizontalPadding,
                        116,
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          FadeSlideEntrance(
                            delay: Duration.zero,
                            duration: const Duration(milliseconds: 300),
                            child: Obx(
                              () => HomeHeaderBar(
                                unreadCount:
                                    controller.unreadNotifications.value,
                                userInitial: controller.userInitial,
                                onNotificationsTap:
                                    controller.onNotificationsTap,
                                onAvatarTap: controller.onAvatarTap,
                              ),
                            ),
                          ),
                          const SizedBox(height: 18),
                          FadeSlideEntrance(
                            delay: const Duration(milliseconds: 45),
                            duration: const Duration(milliseconds: 320),
                            child: Obx(
                              () => Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    '${controller.greetingKey.tr}, ${controller.userName.value}',
                                    style: TextStyle(
                                      fontSize: 13.5,
                                      fontWeight: FontWeight.w600,
                                      color: AppColors.textSecondary,
                                      letterSpacing: isKhmer ? 0 : 0.4,
                                      height: isKhmer ? 1.4 : 1.25,
                                    ),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    'home_headline'.tr,
                                    style: TextStyle(
                                      fontSize: 25,
                                      fontWeight: FontWeight.w800,
                                      color: AppColors.darkNavy,
                                      height: isKhmer ? 1.4 : 1.25,
                                      letterSpacing: isKhmer ? 0 : -0.3,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(height: 16),
                          FadeSlideEntrance(
                            delay: const Duration(milliseconds: 85),
                            duration: const Duration(milliseconds: 360),
                            child: HomeAiBanner(
                              title: 'home_banner_title'.tr,
                              subtitle: 'home_banner_subtitle'.tr,
                              buttonLabel: 'home_start_ai_plan'.tr,
                              isKhmer: isKhmer,
                              onStartPlan: controller.onStartAiPlan,
                            ),
                          ),
                          const SizedBox(height: 20),
                          FadeSlideEntrance(
                            delay: const Duration(milliseconds: 120),
                            duration: const Duration(milliseconds: 360),
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Expanded(
                                  child: Text(
                                    'home_your_business'.tr,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 19,
                                      fontWeight: FontWeight.w800,
                                      color: AppColors.darkNavy,
                                      height: isKhmer ? 1.4 : 1.25,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                TextButton(
                                  onPressed: controller.onViewPlan,
                                  style: TextButton.styleFrom(
                                    foregroundColor: const Color(0xFF5B37E5),
                                    minimumSize: const Size(48, 48),
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 4,
                                      vertical: 8,
                                    ),
                                    textStyle: const TextStyle(
                                      fontSize: 15,
                                      fontWeight: FontWeight.w600,
                                      height: 1.25,
                                    ),
                                  ),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Flexible(
                                        child: Text(
                                          'home_view_plan'.tr,
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                      const SizedBox(width: 4),
                                      const Icon(
                                        Icons.arrow_forward_rounded,
                                        size: 17,
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 6),
                          FadeSlideEntrance(
                            delay: const Duration(milliseconds: 155),
                            duration: const Duration(milliseconds: 360),
                            child: Obx(() {
                              final business = controller.activeBusiness.value;
                              if (business == null) {
                                return const SizedBox.shrink();
                              }
                              return HomeBusinessCard(
                                business: business,
                                isKhmer: isKhmer,
                                onTap: controller.onViewPlan,
                              );
                            }),
                          ),
                          const SizedBox(height: 22),
                          FadeSlideEntrance(
                            delay: const Duration(milliseconds: 190),
                            duration: const Duration(milliseconds: 360),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'home_business_tools'.tr,
                                  style: TextStyle(
                                    fontSize: 19,
                                    fontWeight: FontWeight.w800,
                                    color: AppColors.darkNavy,
                                    height: isKhmer ? 1.4 : 1.25,
                                  ),
                                ),
                                const SizedBox(height: 12),
                                HomeBusinessTools(
                                  tools: controller.businessTools,
                                  isKhmer: isKhmer,
                                  onToolTap: controller.onToolTap,
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),

            // Soft backdrop when radial quick menu is open
            Obx(() {
              final open = controller.isQuickMenuOpen.value;
              return IgnorePointer(
                ignoring: !open,
                child: GestureDetector(
                  onTap: controller.closeQuickMenu,
                  child: AnimatedOpacity(
                    duration: disableAnimations
                        ? Duration.zero
                        : const Duration(milliseconds: 180),
                    opacity: open ? 1.0 : 0.0,
                    child: Container(
                      color: const Color(0xFFEAF1FC).withValues(alpha: 0.42),
                    ),
                  ),
                ),
              );
            }),

            // Floating bottom pill nav + expanding radial menu overlaid in Stack
            Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              child: Obx(
                () => HomeBottomNav(
                  selectedIndex: controller.selectedTabIndex.value,
                  isMenuOpen: controller.isQuickMenuOpen.value,
                  homeLabel: 'home_nav_home'.tr,
                  profileLabel: 'home_nav_profile'.tr,
                  shopLabel: 'home_quick_shop'.tr,
                  newLabel: 'home_quick_new'.tr,
                  listsLabel: 'home_quick_lists'.tr,
                  onTabSelected: controller.selectTab,
                  onCenterTap: controller.toggleQuickMenu,
                  onDismissMenu: controller.closeQuickMenu,
                  onShopTap: controller.onQuickShopTap,
                  onNewTap: controller.onQuickNewTap,
                  onListsTap: controller.onQuickListsTap,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
