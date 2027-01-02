import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/core/services/auth_session_service.dart';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/models/login_request_model.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/auth/services/auth_api_client.dart';
import 'package:mobile_app/features/home/view_models/home_view_model.dart';
import 'package:mobile_app/main.dart';
import 'helpers/fake_login_repository.dart';

const String _testUserUuid = '550e8400-e29b-41d4-a716-446655440000';
const String _testNewUserUuid = '6ba7b810-9dad-11d1-80b4-00c04fd430c8';
const String _testNewestUserUuid = '7c9e6679-7425-40de-944b-e07fc1f90ae7';

AuthSessionModel _buildSession({
  required String token,
  required String email,
  required String fullName,
  String userId = _testUserUuid,
}) {
  return AuthSessionModel(
    accessToken: token,
    tokenType: 'Bearer',
    expiresInMs: 86400000,
    user: UserProfileModel(
      id: userId,
      email: email,
      fullName: fullName,
      role: 'ENTREPRENEUR',
      accountStatus: 'ACTIVE',
      languagePreference: 'en',
      createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
    ),
  );
}

void main() {
  late FakeLoginRepository fakeRepo;
  late AuthSessionService sessionService;

  setUp(() {
    fakeRepo = FakeLoginRepository();
    sessionService = AuthSessionService();
    Get.put<LoginRepository>(fakeRepo, permanent: true);
    Get.put<AuthSessionService>(sessionService, permanent: true);
  });

  tearDown(Get.reset);

  testWidgets('Valid JWT profile refresh updates current user on Home', (
    tester,
  ) async {
    sessionService.saveSession(
      _buildSession(
        token: 'jwt-valid',
        email: 'owner@smartrobor.com',
        fullName: 'Initial Name',
      ),
    );
    fakeRepo.nextProfileResult = ProfileFetchResult(
      status: ProfileFetchStatus.success,
      statusCode: 200,
      profile: UserProfileModel(
        id: _testUserUuid,
        email: 'owner@smartrobor.com',
        fullName: 'Updated Owner',
        role: 'ENTREPRENEUR',
        accountStatus: 'ACTIVE',
        languagePreference: 'en',
        createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
      ),
    );

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.home));
    await tester.pumpAndSettle();

    expect(find.text('Initial Name'), findsOneWidget);
    await tester.tap(find.text('Refresh profile'));
    await tester.pumpAndSettle();

    expect(fakeRepo.getCurrentUserCalls, 1);
    expect(fakeRepo.lastAuthHeader, 'Bearer jwt-valid');
    expect(sessionService.isAuthenticated, isTrue);
    expect(sessionService.currentUser.value?.fullName, 'Updated Owner');
    expect(find.text('Updated Owner'), findsOneWidget);
    expect(find.text('Profile refreshed from server.'), findsOneWidget);
    expect(Get.currentRoute, AppRoutes.home);
  });

  testWidgets(
    'HTTP 401 clears revoked session, redirects to Login, and blocks back navigation',
    (tester) async {
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-revoked',
          email: 'owner@smartrobor.com',
          fullName: 'Owner Revoked',
        ),
      );
      fakeRepo.nextProfileResult = const ProfileFetchResult(
        status: ProfileFetchStatus.unauthorized,
        statusCode: 401,
        messageKey: 'auth_error_session_expired',
        serverMessage: 'Authentication required',
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Refresh profile'));
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isFalse);
      expect(sessionService.currentUser.value, isNull);
      expect(Get.currentRoute, AppRoutes.login);
      expect(find.text('Welcome back'), findsOneWidget);
      expect(Get.key.currentState?.canPop(), isFalse);

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
    },
  );

  testWidgets(
    'HTTP 500, network offline, timeout, and malformed responses preserve active session',
    (tester) async {
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-keep',
          email: 'owner@smartrobor.com',
          fullName: 'Owner Kept',
        ),
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      final cases = [
        (
          const ProfileFetchResult(
            status: ProfileFetchStatus.serverError,
            statusCode: 500,
            messageKey: 'home_profile_refresh_failed',
          ),
          'Could not refresh profile. Please try again.',
        ),
        (
          const ProfileFetchResult(
            status: ProfileFetchStatus.networkError,
            messageKey: 'auth_error_network',
          ),
          'Cannot connect to SmartRobor server. Please check your network.',
        ),
        (
          const ProfileFetchResult(
            status: ProfileFetchStatus.timeout,
            messageKey: 'auth_error_timeout',
          ),
          'Request timed out. Please try again.',
        ),
        (
          const ProfileFetchResult(
            status: ProfileFetchStatus.malformedResponse,
            statusCode: 200,
            messageKey: 'auth_error_unexpected_response',
          ),
          'Unexpected response from the server.',
        ),
      ];

      for (final (result, expectedMessage) in cases) {
        fakeRepo.nextProfileResult = result;
        await tester.ensureVisible(find.text('Refresh profile'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Refresh profile'));
        await tester.pumpAndSettle();

        expect(sessionService.isAuthenticated, isTrue);
        expect(sessionService.authorizationHeader, 'Bearer jwt-keep');
        expect(Get.currentRoute, AppRoutes.home);
        expect(find.text(expectedMessage), findsOneWidget);
      }
    },
  );

  testWidgets('Overlapping profile refresh calls are blocked while in flight', (
    tester,
  ) async {
    final gate = Completer<ProfileFetchResult>();
    fakeRepo.onGetCurrentUser = (_) => gate.future;
    sessionService.saveSession(
      _buildSession(
        token: 'jwt-overlap',
        email: 'owner@smartrobor.com',
        fullName: 'Overlap User',
      ),
    );

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.home));
    await tester.pumpAndSettle();

    final vm = Get.find<HomeViewModel>();
    final first = vm.refreshProfile();
    await tester.pump();
    final second = vm.refreshProfile();
    expect(fakeRepo.getCurrentUserCalls, 1);

    gate.complete(
      ProfileFetchResult(
        status: ProfileFetchStatus.success,
        statusCode: 200,
        profile: UserProfileModel(
          id: _testUserUuid,
          email: 'owner@smartrobor.com',
          fullName: 'Overlap Refreshed',
          role: 'ENTREPRENEUR',
          accountStatus: 'ACTIVE',
          languagePreference: 'en',
          createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
        ),
      ),
    );
    await first;
    await second;
    await tester.pumpAndSettle();

    expect(fakeRepo.getCurrentUserCalls, 1);
    expect(sessionService.currentUser.value?.fullName, 'Overlap Refreshed');
  });

  testWidgets(
    'Logout during in-flight refresh ignores late 200 and 401 responses',
    (tester) async {
      final gate200 = Completer<ProfileFetchResult>();
      fakeRepo.onGetCurrentUser = (_) => gate200.future;
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-logout-200',
          email: 'owner@smartrobor.com',
          fullName: 'Logout User',
        ),
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      final vm = Get.find<HomeViewModel>();
      final inFlight = vm.refreshProfile();
      await tester.pump();
      vm.signOut();
      await tester.pumpAndSettle();

      expect(Get.currentRoute, AppRoutes.login);
      expect(sessionService.isAuthenticated, isFalse);

      gate200.complete(
        ProfileFetchResult(
          status: ProfileFetchStatus.success,
          statusCode: 200,
          profile: UserProfileModel(
            id: _testUserUuid,
            email: 'owner@smartrobor.com',
            fullName: 'Should Not Appear',
            role: 'ENTREPRENEUR',
            accountStatus: 'ACTIVE',
            languagePreference: 'en',
            createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
          ),
        ),
      );
      await inFlight;
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isFalse);
      expect(sessionService.currentUser.value, isNull);
      expect(Get.currentRoute, AppRoutes.login);

      // Re-authenticate and verify a late 401 after logout also does nothing.
      final gate401 = Completer<ProfileFetchResult>();
      fakeRepo.onGetCurrentUser = (_) => gate401.future;
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-logout-401',
          email: 'owner@smartrobor.com',
          fullName: 'Logout User 2',
        ),
      );
      Get.offAllNamed<void>(AppRoutes.home);
      await tester.pumpAndSettle();

      final vm2 = Get.find<HomeViewModel>();
      final inFlight401 = vm2.refreshProfile();
      await tester.pump();
      vm2.signOut();
      await tester.pumpAndSettle();

      gate401.complete(
        const ProfileFetchResult(
          status: ProfileFetchStatus.unauthorized,
          statusCode: 401,
          messageKey: 'auth_error_session_expired',
          serverMessage: 'Late revoked response',
        ),
      );
      await inFlight401;
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isFalse);
      expect(sessionService.currentUser.value, isNull);
      expect(Get.currentRoute, AppRoutes.login);
      expect(find.text('Late revoked response'), findsNothing);
    },
  );

  testWidgets(
    'New login before old refresh returns prevents stale 401 or 200 from corrupting newer session',
    (tester) async {
      final stale401Gate = Completer<ProfileFetchResult>();
      fakeRepo.onGetCurrentUser = (header) {
        if (header == 'Bearer jwt-old') {
          return stale401Gate.future;
        }
        return Future.value(
          ProfileFetchResult(
            status: ProfileFetchStatus.success,
            statusCode: 200,
            profile: UserProfileModel(
              id: _testNewUserUuid,
              email: 'new@smartrobor.com',
              fullName: 'New User',
              role: 'ENTREPRENEUR',
              accountStatus: 'ACTIVE',
              languagePreference: 'en',
              createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
            ),
          ),
        );
      };

      sessionService.saveSession(
        _buildSession(
          token: 'jwt-old',
          email: 'old@smartrobor.com',
          fullName: 'Old User',
        ),
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      final vm = Get.find<HomeViewModel>();
      final staleCall = vm.refreshProfile();
      await tester.pump();

      // Simulate newer login completing before the old /auth/me request finishes.
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-new',
          email: 'new@smartrobor.com',
          fullName: 'New User',
        ),
      );

      stale401Gate.complete(
        const ProfileFetchResult(
          status: ProfileFetchStatus.unauthorized,
          statusCode: 401,
          messageKey: 'auth_error_session_expired',
          serverMessage: 'Old token revoked',
        ),
      );
      await staleCall;
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isTrue);
      expect(sessionService.authorizationHeader, 'Bearer jwt-new');
      expect(sessionService.currentUser.value?.fullName, 'New User');
      expect(Get.currentRoute, AppRoutes.home);

      // Repeat with a stale 200 profile response from the previous session.
      final stale200Gate = Completer<ProfileFetchResult>();
      fakeRepo.onGetCurrentUser = (header) {
        if (header == 'Bearer jwt-new') {
          return stale200Gate.future;
        }
        return Future.value(
          ProfileFetchResult(
            status: ProfileFetchStatus.success,
            statusCode: 200,
            profile: UserProfileModel(
              id: _testNewestUserUuid,
              email: 'newest@smartrobor.com',
              fullName: 'Newest User',
              role: 'ENTREPRENEUR',
              accountStatus: 'ACTIVE',
              languagePreference: 'en',
              createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
            ),
          ),
        );
      };

      final stale200Call = vm.refreshProfile();
      await tester.pump();

      sessionService.saveSession(
        _buildSession(
          token: 'jwt-newest',
          email: 'newest@smartrobor.com',
          fullName: 'Newest User',
        ),
      );
      stale200Gate.complete(
        ProfileFetchResult(
          status: ProfileFetchStatus.success,
          statusCode: 200,
          profile: UserProfileModel(
            id: _testUserUuid,
            email: 'old@smartrobor.com',
            fullName: 'Stale Overwrite Attempt',
            role: 'ENTREPRENEUR',
            accountStatus: 'ACTIVE',
            languagePreference: 'en',
            createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
          ),
        ),
      );
      await stale200Call;
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isTrue);
      expect(sessionService.authorizationHeader, 'Bearer jwt-newest');
      expect(sessionService.currentUser.value?.fullName, 'Newest User');
      expect(find.text('Stale Overwrite Attempt'), findsNothing);
    },
  );

  testWidgets(
    'Password reset invalidates previous JWT session and allows login with new password',
    (tester) async {
      // Seed prior session and revoke it via fake password reset outside FakeAsync timers.
      late AuthSessionModel oldSession;
      await tester.runAsync(() async {
        final loginResult1 = await fakeRepo.login(
          const LoginRequestModel(
            identifier: 'owner@smartrobor.com',
            password: 'OldPassword1',
            rememberMe: false,
          ),
        );
        oldSession = loginResult1.session!;
        final resetReq = await fakeRepo.requestPasswordResetCode(
          'owner@smartrobor.com',
        );
        final verified = await fakeRepo.verifyResetCode(
          resetId: resetReq.resetId!,
          destination: 'owner@smartrobor.com',
          code: fakeRepo.validResetOtp,
        );
        final confirmed = await fakeRepo.resetPassword(
          resetId: resetReq.resetId!,
          destination: 'owner@smartrobor.com',
          resetToken: verified.resetToken!,
          newPassword: 'NewPassword2',
        );
        expect(confirmed.success, isTrue);
      });
      sessionService.saveSession(oldSession);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      // Refresh with old JWT now returns 401 -> clears session and redirects to Login.
      await tester.tap(find.text('Refresh profile'));
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isFalse);
      expect(Get.currentRoute, AppRoutes.login);
      expect(Get.key.currentState?.canPop(), isFalse);

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();

      // Logging in again issues a fresh JWT that succeeds on /auth/me.
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'owner@smartrobor.com');
      await tester.enterText(fields.at(1), 'NewPassword2');
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isTrue);
      expect(
        sessionService.authorizationHeader,
        isNot(equals('Bearer ${oldSession.accessToken}')),
      );
      expect(Get.currentRoute, AppRoutes.home);

      await tester.tap(find.text('Refresh profile'));
      await tester.pumpAndSettle();
      expect(sessionService.isAuthenticated, isTrue);
      expect(find.text('Profile refreshed from server.'), findsOneWidget);
    },
  );

  testWidgets(
    'Malformed profile JSON from AuthApiClient preserves previous user and JWT without logout',
    (tester) async {
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-keep-safe',
          email: 'owner@smartrobor.com',
          fullName: 'Original Owner',
        ),
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.home),
      );
      await tester.pumpAndSettle();

      final malformedBodies = [
        {
          'data': {'id': false, 'email': []},
        },
        {
          'data': {'id': 'u-1', 'email': 'incomplete@smartrobor.com'},
        },
        {
          'data': {
            'id': 'not-a-uuid',
            'email': 'owner@smartrobor.com',
            'fullName': 'Bad UUID',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
        {
          'data': {
            'id': _testUserUuid,
            'email': 'not-an-email',
            'fullName': 'Bad Email',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
        {
          'data': {
            'id': _testUserUuid,
            'email': '${'a' * 65}@example.com',
            'fullName': 'Overlong Local Part',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
        {
          'data': {
            'id': _testUserUuid,
            'email': 'owner@smartrobor.com',
            'fullName': 'Bad Leap Date',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'createdAt': '2027-02-30T00:00:00Z',
          },
        },
        {
          'data': {
            'id': _testUserUuid,
            'email': 'owner@smartrobor.com',
            'fullName': 'Date Only',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'createdAt': '2027-01-02',
          },
        },
      ];

      for (final body in malformedBodies) {
        fakeRepo.nextProfileResult = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: body,
        );
        expect(
          fakeRepo.nextProfileResult!.status,
          ProfileFetchStatus.malformedResponse,
        );

        await tester.ensureVisible(find.text('Refresh profile'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Refresh profile'));
        await tester.pumpAndSettle();

        expect(sessionService.isAuthenticated, isTrue);
        expect(sessionService.authorizationHeader, 'Bearer jwt-keep-safe');
        expect(sessionService.currentUser.value?.fullName, 'Original Owner');
        expect(sessionService.currentUser.value?.email, 'owner@smartrobor.com');
        expect(sessionService.currentUser.value?.role, 'ENTREPRENEUR');
        expect(sessionService.currentUser.value?.accountStatus, 'ACTIVE');
        expect(Get.currentRoute, AppRoutes.home);
        expect(
          find.text('Unexpected response from the server.'),
          findsOneWidget,
        );
      }

      // Subsequent HTTP 401 still revokes the session and redirects to Login.
      fakeRepo.nextProfileResult = const ProfileFetchResult(
        status: ProfileFetchStatus.unauthorized,
        statusCode: 401,
        messageKey: 'auth_error_session_expired',
        serverMessage: 'Authentication required',
      );
      await tester.ensureVisible(find.text('Refresh profile'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Refresh profile'));
      await tester.pumpAndSettle();

      expect(sessionService.isAuthenticated, isFalse);
      expect(Get.currentRoute, AppRoutes.login);

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
    },
  );

  testWidgets(
    'Login rejects Basic tokenType without navigating to Home or overwriting existing session',
    (tester) async {
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-existing',
          email: 'existing@smartrobor.com',
          fullName: 'Existing Owner',
        ),
      );
      final epochBefore = sessionService.sessionEpoch;

      fakeRepo.nextLoginResult = AuthApiClient.parseAuthSessionResponse(
        statusCode: 200,
        body: {
          'data': {
            'accessToken': 'jwt-basic',
            'tokenType': 'Basic',
            'expiresInMs': 86400000,
            'user': {
              'id': _testNewUserUuid,
              'email': 'new@smartrobor.com',
              'fullName': 'New Owner',
              'role': 'ENTREPRENEUR',
              'accountStatus': 'ACTIVE',
              'languagePreference': 'en',
              'createdAt': '2026-12-31T08:00:00Z',
            },
          },
        },
      );
      expect(fakeRepo.nextLoginResult!.success, isFalse);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'new@smartrobor.com');
      await tester.enterText(fields.at(1), 'secret123');
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(Get.currentRoute, AppRoutes.login);
      expect(find.text('Unexpected response from the server.'), findsOneWidget);
      expect(sessionService.sessionEpoch, epochBefore);
      expect(sessionService.authorizationHeader, 'Bearer jwt-existing');
      expect(sessionService.currentUser.value?.fullName, 'Existing Owner');

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
    },
  );

  testWidgets(
    'Registration OTP rejects Basic tokenType without navigating to Home or overwriting existing session',
    (tester) async {
      sessionService.saveSession(
        _buildSession(
          token: 'jwt-existing',
          email: 'existing@smartrobor.com',
          fullName: 'Existing Owner',
        ),
      );
      final epochBefore = sessionService.sessionEpoch;

      fakeRepo.nextVerifyRegistrationResult =
          AuthApiClient.parseVerifyOtpResponse(
            statusCode: 201,
            body: {
              'data': {
                'accessToken': 'jwt-basic',
                'tokenType': 'Basic',
                'expiresInMs': 86400000,
                'user': {
                  'id': _testNewUserUuid,
                  'email': 'new@smartrobor.com',
                  'fullName': 'New Owner',
                  'role': 'ENTREPRENEUR',
                  'accountStatus': 'ACTIVE',
                  'languagePreference': 'en',
                  'createdAt': '2026-12-31T08:00:00Z',
                },
              },
            },
          );
      expect(fakeRepo.nextVerifyRegistrationResult!.success, isFalse);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      Get.toNamed<void>(
        AppRoutes.verification,
        arguments: const VerificationRouteArgs(
          destination: 'new@smartrobor.com',
          purpose: VerificationPurpose.registration,
          registrationId: 'reg-basic-1',
          showSentBanner: true,
        ),
      );
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField).first, '654321');
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(Get.currentRoute, AppRoutes.verification);
      expect(find.text('Unexpected response from the server.'), findsOneWidget);
      expect(sessionService.sessionEpoch, epochBefore);
      expect(sessionService.authorizationHeader, 'Bearer jwt-existing');
      expect(sessionService.currentUser.value?.fullName, 'Existing Owner');
    },
  );
}
