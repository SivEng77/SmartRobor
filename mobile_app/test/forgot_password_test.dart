import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/features/auth/widgets/check_email_banner.dart';
import 'package:mobile_app/features/auth/widgets/login_gradient_button.dart';
import 'package:mobile_app/main.dart';

void main() {
  tearDown(Get.reset);

  testWidgets(
    'Login Forgot password navigates through ForgotPassword to Verification with banner, wrong-code error, and resend',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      // Navigate from Login -> Forgot Password
      await tester.tap(find.text('Forgot password?'));
      await tester.pumpAndSettle();

      expect(find.text('Forgot password?'), findsOneWidget);
      expect(find.text('No worries, we got you.'), findsOneWidget);
      expect(find.text('Send code'), findsOneWidget);
      expect(
        tester.getSize(find.byType(LoginGradientButton)).height,
        greaterThanOrEqualTo(54.0),
      );

      // Empty submit shows inline validation error.
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );

      // Valid email navigates to Verification with top banner visible.
      await tester.enterText(find.byType(TextField), 'owner@smartrobor.com');
      await tester.tap(find.text('Send code'));
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();

      expect(find.text('Check your email'), findsOneWidget);
      expect(
        find.text('If an account exists for this email, the code is on its way.'),
        findsOneWidget,
      );
      expect(
        find.text('We sent a code to\nowner@smartrobor.com'),
        findsOneWidget,
      );
      expect(find.text('Code expires in 3:00'), findsOneWidget);

      // Dismiss top banner.
      await tester.tap(find.byTooltip('Close'));
      await tester.pumpAndSettle();
      final opacity = tester.widget<AnimatedOpacity>(
        find.ancestor(
          of: find.byType(CheckEmailBanner),
          matching: find.byType(AnimatedOpacity),
        ),
      );
      expect(opacity.opacity, 0.0);

      // Enter wrong 6-digit code -> triggers error state.
      await tester.enterText(find.byType(TextField), '000000');
      await tester.pump(const Duration(milliseconds: 450));
      await tester.pumpAndSettle();
      expect(find.text('Wrong code, try again.'), findsOneWidget);

      // Tap Send Again -> clears error and shows banner again.
      await tester.tap(find.text('Send Again'));
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();
      expect(find.text('Wrong code, try again.'), findsNothing);
      expect(find.text('Code expires in 3:00'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Verification accepts 123456, handles mismatch error, resets password, and returns to Login',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.verification),
      );
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), '123456');
      await tester.pump(const Duration(milliseconds: 450));
      await tester.pumpAndSettle();

      // Now on Set new password screen
      expect(find.text('Set new password'), findsOneWidget);
      expect(
        find.text('Choose a strong password for your account'),
        findsOneWidget,
      );
      expect(find.text('Reset password'), findsOneWidget);
      expect(find.text('Back to sign in'), findsOneWidget);

      // Mismatch error check
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'StrongPass8');
      await tester.enterText(fields.at(1), 'DifferentPass8');
      await tester.tap(find.text('Reset password'));
      await tester.pumpAndSettle();
      expect(find.text('Passwords do not match, try again.'), findsOneWidget);

      // Valid matching password -> Password Changed! -> Back to sign in -> Login
      await tester.enterText(fields.at(1), 'StrongPass8');
      await tester.tap(find.text('Reset password'));
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();

      expect(find.text('Password Changed!'), findsOneWidget);
      expect(find.text('Your account is ready to use again'), findsOneWidget);
      expect(
        find.text('Your password has been reset successfully.'),
        findsOneWidget,
      );

      await tester.tap(find.text('Back to sign in'));
      await tester.pumpAndSettle();
      expect(find.text('Welcome back'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'ResetPassword enforces 72 UTF-8 byte limit and renders Khmer at 320dp without overflow',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1.0;
      tester.platformDispatcher.textScaleFactorTestValue = 1.15;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.resetPassword),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      // 25 Khmer chars = 75 UTF-8 bytes (> 72 byte limit)
      final longKhmer = 'ក' * 25;
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), longKhmer);
      await tester.enterText(fields.at(1), longKhmer);
      await tester.ensureVisible(find.text('Reset password'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Reset password'));
      await tester.pumpAndSettle();

      expect(
        find.text('Password must not exceed 72 UTF-8 bytes.'),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);

      // Also confirm PasswordChangedView renders cleanly on narrow 320dp
      Get.offAllNamed<void>(AppRoutes.passwordChanged);
      await tester.pumpAndSettle();
      expect(find.text('Password Changed!'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Compact 360dp Khmer and narrow 320dp ForgotPassword and Verification render without overflow',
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

      await tester.ensureVisible(find.text('ភ្លេចពាក្យសម្ងាត់?'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('ភ្លេចពាក្យសម្ងាត់?'));
      await tester.pumpAndSettle();

      expect(find.text('ភ្លេចពាក្យសម្ងាត់?'), findsOneWidget);
      expect(tester.takeException(), isNull);

      tester.view.physicalSize = const Size(320, 640);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      await tester.enterText(find.byType(TextField), 'owner@smartrobor.com');
      await tester.ensureVisible(find.text('ផ្ញើលេខកូដ'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('ផ្ញើលេខកូដ'));
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();

      expect(find.text('ពិនិត្យអ៊ីមែលរបស់អ្នក'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}
