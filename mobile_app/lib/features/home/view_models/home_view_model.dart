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

  bool _isRedirectingToLogin = false;
  int _activeRequestToken = 0;

  UserProfileModel? get user => _sessionService.currentUser.value;
  Rxn<UserProfileModel> get userRx => _sessionService.currentUser;
  bool get hasToken => _sessionService.isAuthenticated;

  @override
  void onReady() {
    super.onReady();
    if (!_sessionService.isAuthenticated) {
      _redirectToLoginOnce();
    }
  }

  Future<void> refreshProfile() async {
    if (isRefreshing.value || _isRedirectingToLogin) return;
    final capturedHeader = _sessionService.authorizationHeader;
    final capturedEpoch = _sessionService.sessionEpoch;
    if (capturedHeader == null) {
      _redirectToLoginOnce();
      return;
    }

    final requestToken = ++_activeRequestToken;
    isRefreshing.value = true;
    statusMessage.value = null;
    try {
      final result = await _repository.getCurrentUser(capturedHeader);
      // Ignore late responses after logout, controller disposal, or a newer login.
      if (isClosed ||
          _isRedirectingToLogin ||
          !_sessionService.isMatchingSession(
            sessionEpoch: capturedEpoch,
            authorizationHeader: capturedHeader,
          )) {
        return;
      }

      if (result.isSuccess) {
        final updated = _sessionService.updateUserIfMatching(
          sessionEpoch: capturedEpoch,
          authorizationHeader: capturedHeader,
          user: result.profile!,
        );
        if (updated) {
          statusMessage.value = 'home_profile_refreshed'.tr;
        }
      } else if (result.isUnauthorized) {
        // Clear only the exact session whose JWT was revoked/expired.
        final cleared = _sessionService.clearSessionIfMatching(
          sessionEpoch: capturedEpoch,
          authorizationHeader: capturedHeader,
        );
        if (cleared) {
          _redirectToLoginOnce(
            feedbackMessage:
                result.serverMessage ?? 'auth_error_session_expired'.tr,
          );
        }
      } else {
        // Preserve active session on transient errors (network, timeout, 5xx, malformed, 403).
        statusMessage.value =
            result.serverMessage ??
            (result.messageKey ?? 'home_profile_refresh_failed').tr;
      }
    } finally {
      if (!isClosed && _activeRequestToken == requestToken) {
        isRefreshing.value = false;
      }
    }
  }

  void signOut() {
    if (_isRedirectingToLogin) return;
    _sessionService.clearSession();
    _redirectToLoginOnce();
  }

  void _redirectToLoginOnce({String? feedbackMessage}) {
    if (_isRedirectingToLogin) return;
    _isRedirectingToLogin = true;
    FocusManager.instance.primaryFocus?.unfocus();
    // Clear route history so Back cannot return to authenticated screens.
    if (Get.currentRoute != AppRoutes.login) {
      Get.offAllNamed<void>(AppRoutes.login);
    }
    if (feedbackMessage != null && Get.overlayContext != null) {
      Get.snackbar(
        'login_error_title'.tr,
        feedbackMessage,
        snackPosition: SnackPosition.BOTTOM,
        margin: const EdgeInsets.all(16),
        duration: const Duration(seconds: 3),
      );
    }
  }
}
