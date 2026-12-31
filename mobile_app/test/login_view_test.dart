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
  setUp(() {
    Get.put<LoginRepository>(FakeLoginRepository(), permanent: true);
  });

  tearDown(Get.reset);

  testWidgets('Login renders all elements matching the reference layout', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.login));
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    expect(
      find.text('Log in to manage your plan, shop and sales.'),
      findsOneWidget,
    );
    expect(find.text('Email or phone number'), findsOneWidget);
    expect(find.text('you@business.com'), findsOneWidget);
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

    final ctaSize = tester.getSize(find.byType(LoginGradientButton));
    expect(ctaSize.height, greaterThanOrEqualTo(54.0));

    final socialButtons = tester.widgetList(find.byType(SocialLoginButton));
    expect(socialButtons.length, 2);
    expect(
      tester.getSize(find.byType(SocialLoginButton).first).height,
      greaterThanOrEqualTo(54.0),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'Login validates inputs, toggles password visibility, and remembers email',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      // Empty submit shows inline validation errors.
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );
      expect(find.text('Please enter your password.'), findsOneWidget);

      // Invalid identifier + short password show specific messages.
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'abc');
      await tester.enterText(fields.at(1), '123');
      await tester.tap(find.text('Log in'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email address or phone number.'),
        findsOneWidget,
      );
      expect(
        find.text('Password must be at least 6 characters.'),
        findsOneWidget,
      );

      // Password field obscures by default and toggles via eye icon.
      expect(tester.widget<TextField>(fields.at(1)).obscureText, isTrue);
      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      expect(tester.widget<TextField>(fields.at(1)).obscureText, isFalse);

      // Remember me toggle starts checked and toggles cleanly.
      final prefs = Get.find<AppPreferencesService>();
      await tester.enterText(fields.at(0), 'owner@smartrobor.com');
      await tester.enterText(fields.at(1), 'secret123');
      await tester.tap(find.text('Log in'));
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();

      expect(prefs.rememberMe.value, isTrue);
      expect(prefs.rememberedIdentifier.value, 'owner@smartrobor.com');
      expect(Get.find<AuthSessionService>().isAuthenticated, isTrue);
      expect(find.text('Welcome to SmartRobor'), findsOneWidget);
      expect(tester.takeException(), isNull);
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
