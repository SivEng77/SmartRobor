import 'package:get/get.dart';
import '../../features/auth/models/login_request_model.dart';

/// In-memory JWT session state.
class AuthSessionService extends GetxService {
  final RxnString accessToken = RxnString();
  final RxString tokenType = 'Bearer'.obs;
  final RxInt expiresInMs = 0.obs;
  final Rxn<UserProfileModel> currentUser = Rxn<UserProfileModel>();

  // Monotonic counter bumped on every login/logout so stale async responses
  // cannot overwrite or revoke a newer authenticated session.
  int _sessionEpoch = 0;

  int get sessionEpoch => _sessionEpoch;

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

  bool isMatchingSession({
    required int sessionEpoch,
    required String authorizationHeader,
  }) {
    return isAuthenticated &&
        _sessionEpoch == sessionEpoch &&
        this.authorizationHeader == authorizationHeader;
  }

  void saveSession(AuthSessionModel session) {
    // Defense-in-depth: never mutate session state or bump epoch for invalid tokens.
    if (session.tokenType != AuthSessionModel.expectedTokenType ||
        !AuthSessionModel.isValidTokenValue(session.accessToken) ||
        session.expiresInMs <= 0) {
      throw const FormatException(
        'Cannot save invalid authentication session.',
      );
    }
    _sessionEpoch += 1;
    accessToken.value = session.accessToken;
    tokenType.value = session.tokenType;
    expiresInMs.value = session.expiresInMs;
    currentUser.value = session.user;
  }

  void updateUser(UserProfileModel user) {
    currentUser.value = user;
  }

  bool updateUserIfMatching({
    required int sessionEpoch,
    required String authorizationHeader,
    required UserProfileModel user,
  }) {
    if (!isMatchingSession(
      sessionEpoch: sessionEpoch,
      authorizationHeader: authorizationHeader,
    )) {
      return false;
    }
    currentUser.value = user;
    return true;
  }

  bool clearSessionIfMatching({
    required int sessionEpoch,
    required String authorizationHeader,
  }) {
    if (!isMatchingSession(
      sessionEpoch: sessionEpoch,
      authorizationHeader: authorizationHeader,
    )) {
      return false;
    }
    clearSession();
    return true;
  }

  void clearSession() {
    _sessionEpoch += 1;
    accessToken.value = null;
    tokenType.value = 'Bearer';
    expiresInMs.value = 0;
    currentUser.value = null;
  }
}
