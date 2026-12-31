import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/auth_session_service.dart';
import '../../auth/models/login_request_model.dart';
import '../../auth/repositories/login_repository.dart';

/// Home state for JWT check and sign out.
class HomeViewModel extends GetxController {
  HomeViewModel({required this._sessionService, required this._repository});

  final AuthSessionService _sessionService;
  final LoginRepository _repository;

  final RxBool isRefreshing = false.obs;
  final RxnString statusMessage = RxnString();

  UserProfileModel? get user => _sessionService.currentUser.value;
  Rxn<UserProfileModel> get userRx => _sessionService.currentUser;
  bool get hasToken => _sessionService.isAuthenticated;

  Future<void> refreshProfile() async {
    if (isRefreshing.value) return;
    final authHeader = _sessionService.authorizationHeader;
    if (authHeader == null) {
      signOut();
      return;
    }

    isRefreshing.value = true;
    statusMessage.value = null;
    try {
      final profile = await _repository.getCurrentUser(authHeader);
      if (isClosed) return;
      if (profile != null) {
        _sessionService.updateUser(profile);
        statusMessage.value = 'home_profile_refreshed'.tr;
      } else {
        statusMessage.value = 'home_profile_refresh_failed'.tr;
      }
    } finally {
      if (!isClosed) {
        isRefreshing.value = false;
      }
    }
  }

  void signOut() {
    FocusManager.instance.primaryFocus?.unfocus();
    _sessionService.clearSession();
    Get.offAllNamed<void>(AppRoutes.login);
  }
}
