import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../models/home_models.dart';
import '../repositories/home_repository.dart';

/// ViewModel managing Home dashboard state and interactions.
class HomeViewModel extends GetxController {
  HomeViewModel({required this._repository});

  final HomeRepository _repository;

  final RxInt selectedTabIndex = 0.obs;
  final RxBool isQuickMenuOpen = false.obs;
  final RxInt unreadNotifications = 0.obs;
  final RxString userName = ''.obs;
  final Rxn<BusinessSummaryModel> activeBusiness = Rxn<BusinessSummaryModel>();
  late final List<BusinessToolItem> businessTools;

  @override
  void onInit() {
    super.onInit();
    userName.value = _repository.getDemoUserName();
    unreadNotifications.value = _repository.getUnreadNotificationCount();
    activeBusiness.value = _repository.getActiveBusiness();
    businessTools = _repository.getBusinessTools();
  }

  /// Dynamic greeting prefix based on local time of day.
  String get greetingKey {
    final hour = DateTime.now().hour;
    if (hour < 12) return 'home_greeting_morning';
    if (hour < 17) return 'home_greeting_afternoon';
    return 'home_greeting_evening';
  }

  String get userInitial {
    final trimmed = userName.value.trim();
    return trimmed.isEmpty ? 'S' : trimmed[0].toUpperCase();
  }

  void selectTab(int index) {
    closeQuickMenu();
    selectedTabIndex.value = index;
    if (index == 1) {
      // TODO: Switch to Profile view/tab once implemented.
      _showComingSoon('home_nav_profile'.tr);
    }
  }

  void toggleQuickMenu() => isQuickMenuOpen.toggle();

  void closeQuickMenu() {
    if (isQuickMenuOpen.value) {
      isQuickMenuOpen.value = false;
    }
  }

  void onQuickShopTap() {
    closeQuickMenu();
    // TODO: Navigate to Shop screen once implemented.
    _showComingSoon('home_quick_shop'.tr);
  }

  void onQuickNewTap() {
    closeQuickMenu();
    onStartAiPlan();
  }

  void onQuickListsTap() {
    closeQuickMenu();
    // TODO: Navigate to Lists / Projects screen once implemented.
    _showComingSoon('home_quick_lists'.tr);
  }

  void onNotificationsTap() {
    closeQuickMenu();
    // TODO: Open notifications screen once implemented.
    _showComingSoon('home_notifications'.tr);
  }

  void onAvatarTap() {
    selectTab(1);
  }

  void onStartAiPlan() {
    closeQuickMenu();
    // TODO: Navigate to Create Project / AI Plan wizard once implemented.
    _showComingSoon('home_start_ai_plan'.tr);
  }

  void onViewPlan() {
    closeQuickMenu();
    // TODO: Navigate to Project Detail / Plan view once implemented.
    _showComingSoon('home_view_plan'.tr);
  }

  void onToolTap(BusinessToolItem tool) {
    closeQuickMenu();
    // TODO: Navigate to Finance / Compare / Report / Health screens.
    _showComingSoon(tool.labelKey.tr);
  }

  void _showComingSoon(String title) {
    if (Get.overlayContext == null) return;
    Get.snackbar(
      title,
      'login_coming_soon'.tr,
      snackPosition: SnackPosition.TOP,
      margin: const EdgeInsets.all(16),
      duration: const Duration(seconds: 2),
    );
  }
}
