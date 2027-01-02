import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/auth/view_models/verification_view_model.dart';
import 'package:mobile_app/features/auth/widgets/check_email_banner.dart';
import 'package:mobile_app/features/auth/widgets/login_gradient_button.dart';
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
    'Login Forgot password navigates end-to-end with resetId, wrong-code error, resend, resetToken, and Login',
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

      // Reject empty and invalid inputs (accepts valid email or Cambodian phone).
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );

      await tester.enterText(find.byType(TextField), '12345');
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );

      // Valid email navigates to Verification with top banner visible.
      await tester.enterText(find.byType(TextField), 'owner@smartrobor.com');
      await tester.tap(find.text('Send code'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.requestResetCalls, 1);
      expect(fakeRepo.lastResetId, isNotNull);
      expect(find.text('Check your email'), findsOneWidget);
      expect(
        find.text(
          'If an account exists for this email, the code is on its way.',
        ),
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
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(find.text('Wrong code, try again.'), findsOneWidget);

      // Resend stays disabled during cooldown, then enables and restarts.
      final vm = Get.find<VerificationViewModel>();
      final remainingCooldown = vm.resendCooldownRemaining.value;
      expect(remainingCooldown, inInclusiveRange(1, 30));
      expect(find.text('Send Again (${remainingCooldown}s)'), findsOneWidget);
      await tester.tap(find.text('Send Again (${remainingCooldown}s)'));
      await tester.pump();
      expect(fakeRepo.resendResetCalls, 0);

      await tester.pump(Duration(seconds: remainingCooldown));
      await tester.pump();
      expect(find.text('Send Again'), findsOneWidget);
      expect(vm.remainingSeconds.value, lessThan(180));

      await tester.tap(find.text('Send Again'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.resendResetCalls, 1);
      expect(fakeRepo.lastResendResetId, fakeRepo.lastResetId);
      expect(find.text('Wrong code, try again.'), findsNothing);
      expect(find.text('Code expires in 3:00'), findsOneWidget);
      expect(vm.resendCooldownRemaining.value, inInclusiveRange(1, 30));
      expect(find.textContaining('Send Again ('), findsOneWidget);

      // Valid OTP opens Set new password.
      await tester.enterText(find.byType(TextField), '123456');
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.lastVerifiedResetId, fakeRepo.lastResetId);
      expect(fakeRepo.lastResetToken, isNotNull);

      expect(find.text('Set new password'), findsOneWidget);
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'StrongPass8');
      await tester.enterText(fields.at(1), 'DifferentPass8');
      await tester.tap(find.text('Reset password'));
      await tester.pumpAndSettle();
      expect(find.text('Passwords do not match, try again.'), findsOneWidget);

      await tester.enterText(fields.at(1), 'StrongPass8');
      await tester.tap(find.text('Reset password'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.confirmResetCalls, 1);
      expect(find.text('Password Changed!'), findsOneWidget);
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

      Get.offAllNamed<void>(AppRoutes.passwordChanged);
      await tester.pumpAndSettle();
      expect(find.text('Password Changed!'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('ResetPassword rejects missing reset session cleanly', (
    tester,
  ) async {
    await tester.pumpWidget(
      const SmartRoborApp(initialRoute: AppRoutes.resetPassword),
    );
    await tester.pumpAndSettle();

    final fields = find.byType(TextField);
    await tester.enterText(fields.at(0), 'StrongPass8');
    await tester.enterText(fields.at(1), 'StrongPass8');
    await tester.ensureVisible(find.text('Reset password'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Reset password'));
    await tester.pumpAndSettle();

    expect(
      find.text('Your reset session has expired. Please request a new code.'),
      findsOneWidget,
    );
    expect(fakeRepo.confirmResetCalls, 0);
    expect(tester.takeException(), isNull);
  });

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
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(find.text('ពិនិត្យអ៊ីមែលរបស់អ្នក'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Password reset verification blocks overlapping verify and resend requests',
    (WidgetTester tester) async {
      final verifyGate = Completer<void>();
      final resendGate = Completer<void>();
      final gatedRepo = FakeLoginRepository(
        resendCooldownSeconds: 0,
        verifyGate: verifyGate,
        resendGate: resendGate,
      );
      Get.replace<LoginRepository>(gatedRepo);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      final dispatchFuture = gatedRepo.requestPasswordResetCode(
        'owner@smartrobor.com',
      );
      await tester.pump(const Duration(milliseconds: 50));
      final dispatched = await dispatchFuture;
      Get.toNamed<void>(
        AppRoutes.verification,
        arguments: VerificationRouteArgs(
          destination: 'owner@smartrobor.com',
          purpose: VerificationPurpose.passwordReset,
          resetId: dispatched.resetId,
          expiresInSeconds: 180,
          resendCooldownSeconds: 0,
        ),
      );
      await tester.pumpAndSettle();

      final vm = Get.find<VerificationViewModel>();

      // Hold verify in flight: resend must be blocked.
      vm.onCodeChanged('000000');
      await tester.pump();
      expect(vm.isVerifying.value, isTrue);
      await vm.resendCode();
      expect(gatedRepo.resendResetCalls, 0);

      verifyGate.complete();
      await tester.pumpAndSettle();
      expect(gatedRepo.verifyResetCalls, 1);

      // Hold resend in flight: verify must be blocked.
      final resendFuture = vm.resendCode();
      await tester.pump();
      expect(vm.isResending.value, isTrue);
      await vm.verifyCode();
      vm.onCodeChanged('123456');
      expect(gatedRepo.verifyResetCalls, 1);

      resendGate.complete();
      await resendFuture;
      await tester.pumpAndSettle();
      expect(gatedRepo.resendResetCalls, 1);
    },
  );

  testWidgets(
    'ForgotPassword accepts apostrophe email and rejects 65-char local part and 256-char email',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.forgotPassword),
      );
      await tester.pumpAndSettle();

      final emailField = find.byType(TextField);
      await tester.enterText(emailField, '${'a' * 65}@example.com');
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.requestResetCalls, 0);

      final total256 =
          '${'a' * 64}@${'b' * 60}.${'c' * 60}.${'d' * 60}.efgh.com';
      await tester.enterText(emailField, total256);
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.requestResetCalls, 0);

      await tester.enterText(emailField, "o'connor@example.com");
      await tester.tap(find.text('Send code'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.requestResetCalls, 1);
      expect(
        find.text("We sent a code to\no'connor@example.com"),
        findsOneWidget,
      );
    },
  );

  testWidgets(
    'ForgotPassword supports Cambodian phone SMS OTP verification banner',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.forgotPassword),
      );
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), '012 345 678');
      await tester.tap(find.text('Send code'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.requestResetCalls, 1);
      expect(find.text('Check your SMS'), findsOneWidget);
      expect(find.text('We sent a code to\n+855 12 345 678'), findsOneWidget);
    },
  );
}
