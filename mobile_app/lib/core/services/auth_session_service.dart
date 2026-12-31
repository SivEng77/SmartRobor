import 'package:get/get.dart';
import '../../features/auth/models/login_request_model.dart';

/// In-memory JWT session state.
class AuthSessionService extends GetxService {
  final RxnString accessToken = RxnString();
  final RxString tokenType = 'Bearer'.obs;
  final RxInt expiresInMs = 0.obs;
  final Rxn<UserProfileModel> currentUser = Rxn<UserProfileModel>();

  bool get isAuthenticated {
    final token = accessToken.value;
    return token != null && token.isNotEmpty;
  }

  String? get authorizationHeader {
    final token = accessToken.value;
    if (token == null || token.isEmpty) {
      return null;
    }
    return '${tokenType.value} $token';
  }

  void saveSession(AuthSessionModel session) {
    accessToken.value = session.accessToken;
    tokenType.value = session.tokenType.isNotEmpty
        ? session.tokenType
        : 'Bearer';
    expiresInMs.value = session.expiresInMs;
    currentUser.value = session.user;
  }

  void updateUser(UserProfileModel user) {
    currentUser.value = user;
  }

  void clearSession() {
    accessToken.value = null;
    tokenType.value = 'Bearer';
    expiresInMs.value = 0;
    currentUser.value = null;
  }
}
