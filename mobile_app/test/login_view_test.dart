import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/core/services/app_preferences_service.dart';
import 'package:mobile_app/core/services/auth_session_service.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/auth/widgets/login_gradient_button.dart';
import 'package:mobile_app/features/auth/widgets/social_login_button.dart';
import 'package:mobile_app/main.dart';
import 'helpers/fake_login_repository.dart';

void main() {
  late FakeLoginRepository fakeRepo;

  setUp(() {
    fakeRepo = FakeLoginRepository();
    Get.put<LoginRepository>(fakeRepo, permanent: true);
  });

  tearDown(Get.reset);

  testWidgets(
    'Login renders dual email-or-phone elements matching the backend contract',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      expect(find.text('Welcome back'), findsOneWidget);
      expect(
        find.text('Log in to manage your plan, shop and sales.'),
        findsOneWidget,
      );
      expect(find.text('Email or phone number'), findsOneWidget);
      expect(find.text('Enter email or phone'), findsOneWidget);
      expect(find.text('Password'), findsOneWidget);
      expect(find.text('Enter your password'), findsOneWidget);
      expect(find.text('Remember me'), findsOneWidget);
      expect(find.text('Forgot password?'), findsOneWidget);
      expect(find.text('Log in'), findsOneWidget);
      expect(find.text('or continue with'), findsOneWidget);
      expect(find.text('Google'), findsOneWidget);
      expect(find.text('Telegram'), findsOneWidget);
      expect(find.text('New to SmartRobor?'), findsOneWidget);
      expect(find.text('Create account'), findsOneWidget);

      final idField = tester.widget<TextField>(find.byType(TextField).first);
      expect(idField.keyboardType, TextInputType.text);
      expect(idField.autofillHints, contains(AutofillHints.email));
      expect(idField.autofillHints, contains(AutofillHints.telephoneNumber));
      expect(idField.autofillHints, contains(AutofillHints.username));

      final ctaSize = tester.getSize(find.byType(LoginGradientButton));
      expect(ctaSize.height, greaterThanOrEqualTo(54.0));

      final socialButtons = tester.widgetList(find.byType(SocialLoginButton));
      expect(socialButtons.length, 2);
      expect(
        tester.getSize(find.byType(SocialLoginButton).first).height,
        greaterThanOrEqualTo(54.0),
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Login validates email-or-phone input, whitespace, password visibility, and remembers trimmed identifier',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      // Empty submit shows inline validation errors and makes zero API calls.
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );
      expect(find.text('Please enter your password.'), findsOneWidget);
      expect(fakeRepo.loginCalls, 0);

      // Whitespace-only values are rejected with zero API calls.
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), '   ');
      await tester.enterText(fields.at(1), '   ');
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );
      expect(find.text('Please enter your password.'), findsOneWidget);
      expect(fakeRepo.loginCalls, 0);

      // Invalid identifier + overlong (>255) email are rejected with zero API calls.
      await tester.enterText(fields.at(0), 'abc');
      await tester.enterText(fields.at(1), 'pw');
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(find.text('Please enter your password.'), findsNothing);
      expect(fakeRepo.loginCalls, 0);

      await tester.enterText(fields.at(0), '${'a' * 246}@gmail.com');
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.loginCalls, 0);

      // Password field obscures by default and toggles via eye icon.
      expect(tester.widget<TextField>(fields.at(1)).obscureText, isTrue);
      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      expect(tester.widget<TextField>(fields.at(1)).obscureText, isFalse);

      // Surrounding whitespace around email is trimmed; raw password is preserved.
      final prefs = Get.find<AppPreferencesService>();
      await tester.enterText(fields.at(0), '  owner@smartrobor.com  ');
      await tester.enterText(fields.at(1), '  secret123  ');
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();

      expect(fakeRepo.loginCalls, 1);
      expect(fakeRepo.lastLoginRequest?.identifier, 'owner@smartrobor.com');
      expect(fakeRepo.lastLoginRequest?.isPhone, isFalse);
      expect(fakeRepo.lastLoginRequest?.password, '  secret123  ');
      expect(prefs.rememberMe.value, isTrue);
      expect(prefs.rememberedIdentifier.value, 'owner@smartrobor.com');
      expect(Get.find<AuthSessionService>().isAuthenticated, isTrue);
      expect(find.text('Welcome to SmartRobor'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('Login accepts valid Cambodian phone numbers in EN', (
    tester,
  ) async {
    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.login));
    await tester.pumpAndSettle();

    final fields = find.byType(TextField);
    await tester.enterText(fields.at(0), '+855 12 345 678');
    await tester.enterText(fields.at(1), 'secret123');
    await tester.tap(find.text('Log in'));
    await tester.pump(const Duration(milliseconds: 100));
    await tester.pumpAndSettle();
    expect(fakeRepo.loginCalls, 1);
    expect(fakeRepo.lastLoginRequest?.isPhone, isTrue);
    expect(fakeRepo.lastLoginRequest?.identifier, '85512345678');
    expect(Get.currentRoute, AppRoutes.home);
  });

  testWidgets('Login rejects invalid phone inputs in KM with zero API calls', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      const SmartRoborApp(initialRoute: AppRoutes.onboarding),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.text('ភាសាខ្មែរ'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('ភាសាខ្មែរ'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('បន្ទាប់'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('រំលង'));
    await tester.pumpAndSettle();

    expect(find.text('អ៊ីមែល ឬលេខទូរស័ព្ទ'), findsOneWidget);

    final fields = find.byType(TextField);
    await tester.enterText(fields.at(0), '12345');
    await tester.enterText(fields.at(1), 'secret123');
    await tester.tap(find.text('ចូលគណនី'));
    await tester.pumpAndSettle();

    expect(
      find.text('សូមបញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទកម្ពុជាឱ្យបានត្រឹមត្រូវ។'),
      findsOneWidget,
    );
    expect(fakeRepo.loginCalls, 0);
  });

  testWidgets(
    'Login shows error and keeps user signed out on invalid credentials',
    (tester) async {
      final rejectingRepo = FakeLoginRepository(
        loginShouldSucceed: false,
        failureStatusCode: 401,
        failureServerMessage: 'Invalid email or password',
      );
      Get.replace<LoginRepository>(rejectingRepo);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'owner@smartrobor.com');
      await tester.enterText(fields.at(1), 'wrongpass');
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(rejectingRepo.loginCalls, 1);
      expect(Get.find<AuthSessionService>().isAuthenticated, isFalse);
      expect(Get.currentRoute, AppRoutes.login);
      expect(find.text('Invalid email or password'), findsOneWidget);

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
    },
  );

  testWidgets('Login prefills valid remembered Cambodian phone numbers', (
    tester,
  ) async {
    final prefs = Get.put<AppPreferencesService>(
      AppPreferencesService(),
      permanent: true,
    );
    prefs.saveRememberedLogin(remember: true, identifier: '012345678');

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.login));
    await tester.pumpAndSettle();

    final idField = tester.widget<TextField>(find.byType(TextField).first);
    expect(idField.controller?.text, '012345678');
  });

  testWidgets(
    'Login accepts apostrophe emails and rejects >64 local part or >255 total length',
    (tester) async {
      final prefs = Get.put<AppPreferencesService>(
        AppPreferencesService(),
        permanent: true,
      );
      prefs.saveRememberedLogin(
        remember: true,
        identifier: "o'connor@example.com",
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      final fields = find.byType(TextField);
      expect(
        tester.widget<TextField>(fields.at(0)).controller?.text,
        "o'connor@example.com",
      );

      // 65-char local part and valid-structure 256-char email must be rejected.
      await tester.enterText(fields.at(0), '${'a' * 65}@example.com');
      await tester.enterText(fields.at(1), 'secret123');
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.loginCalls, 0);

      final total256 =
          '${'a' * 64}@${'b' * 60}.${'c' * 60}.${'d' * 60}.efgh.com';
      await tester.enterText(fields.at(0), total256);
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.loginCalls, 0);

      // Apostrophe email succeeds and navigates to Home.
      await tester.enterText(fields.at(0), "o'connor@example.com");
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.loginCalls, 1);
      expect(fakeRepo.lastLoginRequest?.identifier, "o'connor@example.com");
      expect(Get.currentRoute, AppRoutes.home);
    },
  );

  testWidgets(
    'Login does not prefill remembered email with 65-character local part',
    (tester) async {
      final prefs = Get.put<AppPreferencesService>(
        AppPreferencesService(),
        permanent: true,
      );
      prefs.saveRememberedLogin(
        remember: true,
        identifier: '${'a' * 65}@example.com',
      );

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      final emailField = tester.widget<TextField>(find.byType(TextField).first);
      expect(emailField.controller?.text, isEmpty);
    },
  );

  testWidgets('Onboarding tour Get Started navigates to Login', (tester) async {
    await tester.pumpWidget(
      const SmartRoborApp(initialRoute: AppRoutes.onboardingTour),
    );
    await tester.pumpAndSettle();

    // Advance through tour screens 1 -> 4 to reach the Get Started button.
    for (var i = 0; i < 3; i++) {
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
    }

    expect(find.text('Get Started'), findsOneWidget);
    await tester.tap(find.text('Get Started'));
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    expect(Get.find<AppPreferencesService>().onboardingCompleted.value, isTrue);
  });

  testWidgets('Onboarding tour Skip navigates to Login', (tester) async {
    await tester.pumpWidget(
      const SmartRoborApp(initialRoute: AppRoutes.onboardingTour),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Skip'));
    await tester.pumpAndSettle();
    expect(find.text('Welcome back'), findsOneWidget);
    expect(Get.find<AppPreferencesService>().onboardingCompleted.value, isTrue);
  });

  testWidgets(
    'Compact 360dp Khmer viewport and narrow 320dp screen render without overflow',
    (tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      tester.platformDispatcher.textScaleFactorTestValue = 1.15;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.onboarding),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('បន្ទាប់'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('រំលង'));
      await tester.pumpAndSettle();

      expect(find.text('សូមស្វាគមន៍ត្រឡប់មកវិញ'), findsOneWidget);
      expect(find.text('ចូលគណនី'), findsOneWidget);
      expect(find.text('ភ្លេចពាក្យសម្ងាត់?'), findsOneWidget);
      expect(tester.takeException(), isNull);

      // Verify narrow < 360 dp layout adjusts horizontal padding cleanly.
      tester.view.physicalSize = const Size(320, 640);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    },
  );
}
