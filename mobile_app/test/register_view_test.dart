import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/core/services/app_preferences_service.dart';
import 'package:mobile_app/core/services/auth_session_service.dart';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/models/register_request_model.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/auth/view_models/verification_view_model.dart';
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

  testWidgets('Register renders 3 inputs with single email or phone field', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      const SmartRoborApp(initialRoute: AppRoutes.register),
    );
    await tester.pumpAndSettle();

    expect(find.text('Create your\naccount'), findsOneWidget);
    expect(find.text('Start planning or selling in\nminutes.'), findsOneWidget);
    expect(find.text('Full name'), findsOneWidget);
    expect(find.text('Enter your full name'), findsOneWidget);
    expect(find.text('Email or phone number'), findsOneWidget);
    expect(find.text('Enter email or phone'), findsOneWidget);
    expect(find.text('Email OTP'), findsNothing);
    expect(find.text('SMS OTP'), findsNothing);
    expect(find.byType(TextField), findsNWidgets(3));
    expect(find.text('Password'), findsOneWidget);
    expect(find.text('At least 8 characters'), findsOneWidget);
    expect(
      find.text('I agree to the Terms and Privacy Policy'),
      findsOneWidget,
    );
    expect(find.text('Create Account'), findsOneWidget);
    expect(find.text('Already have an account?'), findsOneWidget);
    expect(find.text('Log in'), findsOneWidget);

    final ctaSize = tester.getSize(find.byType(LoginGradientButton));
    expect(ctaSize.height, greaterThanOrEqualTo(54.0));
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'Register auto-routes email signup through Email OTP to Home and Sign Out',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.register),
      );
      await tester.pumpAndSettle();

      // Empty submit surfaces all required validation messages.
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pumpAndSettle();

      expect(find.text('Please enter your full name.'), findsOneWidget);
      expect(
        find.text('Please enter your email or phone number.'),
        findsOneWidget,
      );
      expect(find.text('Please enter your password.'), findsOneWidget);
      expect(
        find.text('Please agree to the Terms and Privacy Policy.'),
        findsOneWidget,
      );

      // Reject malformed identifier and >72B Khmer password.
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'S');
      await tester.enterText(fields.at(1), 'not-valid');
      await tester.enterText(fields.at(2), 'ក' * 25);
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pumpAndSettle();

      expect(
        find.text('Full name must be at least 2 characters.'),
        findsOneWidget,
      );
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(
        find.text('Password must not exceed 72 UTF-8 bytes.'),
        findsOneWidget,
      );

      // Toggle password visibility.
      expect(tester.widget<TextField>(fields.at(2)).obscureText, isTrue);
      await tester.ensureVisible(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      expect(tester.widget<TextField>(fields.at(2)).obscureText, isFalse);

      // Fill valid email values, check terms, and request Email OTP.
      await tester.enterText(fields.at(0), 'Sokha Chan');
      await tester.enterText(fields.at(1), 'sokha@smartrobor.com');
      await tester.enterText(fields.at(2), 'securepass8');
      await tester.ensureVisible(
        find.text('I agree to the Terms and Privacy Policy'),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('I agree to the Terms and Privacy Policy'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.requestOtpCalls, 1);
      expect(
        fakeRepo.lastRegisterRequest?.verificationChannel,
        OtpChannel.email,
      );
      expect(find.text('Check your email'), findsOneWidget);
      expect(
        find.text('We sent a 6-digit verification code to confirm your email.'),
        findsOneWidget,
      );

      // Wrong OTP shows error with no session.
      await tester.enterText(find.byType(TextField), '000000');
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(find.text('Invalid verification code'), findsOneWidget);
      expect(Get.find<AuthSessionService>().isAuthenticated, isFalse);

      // Resend stays disabled during cooldown, then enables and restarts.
      final vm = Get.find<VerificationViewModel>();
      final remainingCooldown = vm.resendCooldownRemaining.value;
      expect(remainingCooldown, inInclusiveRange(1, 30));
      expect(find.text('Send Again (${remainingCooldown}s)'), findsOneWidget);
      await tester.tap(find.text('Send Again (${remainingCooldown}s)'));
      await tester.pump();
      expect(fakeRepo.resendOtpCalls, 0);

      await tester.pump(Duration(seconds: remainingCooldown));
      await tester.pump();
      expect(find.text('Send Again'), findsOneWidget);

      await tester.tap(find.text('Send Again'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.resendOtpCalls, 1);
      expect(fakeRepo.lastResendRegistrationId, fakeRepo.lastRegistrationId);
      expect(find.text('Invalid verification code'), findsNothing);
      expect(vm.resendCooldownRemaining.value, inInclusiveRange(1, 30));
      expect(find.textContaining('Send Again ('), findsOneWidget);

      // Valid OTP saves session and opens Home.
      await tester.enterText(find.byType(TextField), '654321');
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.lastVerifyRegistrationId, fakeRepo.lastRegistrationId);
      expect(find.text('Welcome to SmartRobor'), findsOneWidget);
      expect(find.text('sokha@smartrobor.com'), findsOneWidget);
      expect(Get.find<AuthSessionService>().isAuthenticated, isTrue);
      expect(
        Get.find<AppPreferencesService>().rememberedIdentifier.value,
        'sokha@smartrobor.com',
      );

      // Sign out clears session and returns to Login.
      await tester.tap(find.text('Sign out'));
      await tester.pumpAndSettle();
      expect(Get.find<AuthSessionService>().isAuthenticated, isFalse);
      expect(find.text('Welcome back'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Register auto-routes Cambodian phone signup through PlasGate SMS OTP to phone-only Home',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.register),
      );
      await tester.pumpAndSettle();

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'Sokha SMS');
      await tester.enterText(fields.at(1), '012 345 678');
      await tester.enterText(fields.at(2), 'StrongPass8');
      await tester.ensureVisible(
        find.text('I agree to the Terms and Privacy Policy'),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('I agree to the Terms and Privacy Policy'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(fakeRepo.requestOtpCalls, 1);
      expect(fakeRepo.lastRegisterRequest?.verificationChannel, OtpChannel.sms);
      expect(fakeRepo.lastRegisterRequest?.phone, '85512345678');
      expect(find.text('Check your SMS'), findsOneWidget);
      expect(
        find.text(
          'We sent a 6-digit verification code via SMS to confirm your phone number.',
        ),
        findsOneWidget,
      );
      expect(find.textContaining('+855 12 345 678'), findsOneWidget);

      // Resend via SMS works after cooldown.
      final vm = Get.find<VerificationViewModel>();
      await tester.pump(Duration(seconds: vm.resendCooldownRemaining.value));
      await tester.pump();
      await tester.tap(find.text('Send Again'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.resendOtpCalls, 1);

      // Verify SMS OTP saves phone-only session and hides empty email row on Home.
      await tester.enterText(find.byType(TextField), '654321');
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();

      expect(find.text('Welcome to SmartRobor'), findsOneWidget);
      expect(find.text('Verified email'), findsNothing);
      expect(find.text('Phone number (Verified)'), findsOneWidget);
      expect(find.text('+855 12 345 678'), findsOneWidget);
      expect(
        Get.find<AppPreferencesService>().rememberedIdentifier.value,
        '85512345678',
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('Login and Register navigate cleanly back and forth', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.login));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Create account'));
    await tester.pumpAndSettle();
    expect(find.text('Create your\naccount'), findsOneWidget);

    await tester.ensureVisible(find.text('Log in'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Log in'));
    await tester.pumpAndSettle();
    expect(find.text('Welcome back'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'Compact 360dp Khmer and narrow 320dp Register render without overflow',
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
      await tester.scrollUntilVisible(
        find.text('បង្កើតគណនី'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('បង្កើតគណនី'));
      await tester.pumpAndSettle();

      expect(find.text('បង្កើតគណនី\nរបស់អ្នក'), findsOneWidget);
      expect(tester.takeException(), isNull);

      tester.view.physicalSize = const Size(320, 640);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    },
  );

  test(
    'Two concurrent signup requests for one email cannot cross-verify each other',
    () async {
      final first = await fakeRepo.requestRegistrationOtp(
        const RegisterRequestModel(
          fullName: 'Owner A',
          identifier: 'shared@smartrobor.com',
          password: 'PasswordA123',
          agreedToTerms: true,
        ),
      );
      final second = await fakeRepo.requestRegistrationOtp(
        const RegisterRequestModel(
          fullName: 'Other B',
          identifier: 'shared@smartrobor.com',
          password: 'PasswordB999',
          agreedToTerms: true,
        ),
      );

      expect(first.registrationId, isNotNull);
      expect(second.registrationId, isNotNull);
      expect(first.registrationId, isNot(equals(second.registrationId)));

      // Second signup cannot confirm first signup's code.
      final wrongCrossVerify = await fakeRepo.verifyRegistrationOtp(
        registrationId: second.registrationId!,
        email: 'shared@smartrobor.com',
        code: fakeRepo.validRegistrationOtp,
      );
      expect(wrongCrossVerify.success, isFalse);

      // First signup confirms its own credentials cleanly.
      final validFirst = await fakeRepo.verifyRegistrationOtp(
        registrationId: first.registrationId!,
        email: 'shared@smartrobor.com',
        code: fakeRepo.validRegistrationOtp,
      );
      expect(validFirst.success, isTrue);
      expect(validFirst.session?.user.fullName, 'Owner A');
    },
  );

  testWidgets(
    'Registration verification blocks overlapping verify and resend requests',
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

      final dispatchFuture = gatedRepo.requestRegistrationOtp(
        const RegisterRequestModel(
          fullName: 'Overlap User',
          identifier: 'overlap@smartrobor.com',
          password: 'PasswordA123',
          agreedToTerms: true,
        ),
      );
      await tester.pump(const Duration(milliseconds: 50));
      final dispatched = await dispatchFuture;
      Get.toNamed<void>(
        AppRoutes.verification,
        arguments: VerificationRouteArgs(
          destination: 'overlap@smartrobor.com',
          purpose: VerificationPurpose.registration,
          registrationId: dispatched.registrationId,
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
      expect(gatedRepo.resendOtpCalls, 0);

      verifyGate.complete();
      await tester.pumpAndSettle();
      expect(gatedRepo.verifyOtpCalls, 1);

      // Hold resend in flight: verify must be blocked.
      final resendFuture = vm.resendCode();
      await tester.pump();
      expect(vm.isResending.value, isTrue);
      await vm.verifyCode();
      vm.onCodeChanged('654321');
      expect(gatedRepo.verifyOtpCalls, 1);

      resendGate.complete();
      await resendFuture;
      await tester.pumpAndSettle();
      expect(gatedRepo.resendOtpCalls, 1);
    },
  );

  testWidgets(
    'Register accepts apostrophe email and rejects 65-char local part and 256-char email',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.register),
      );
      await tester.pumpAndSettle();

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'Sokha Chan');
      await tester.enterText(fields.at(2), 'StrongPass8');
      await tester.ensureVisible(
        find.text('I agree to the Terms and Privacy Policy'),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('I agree to the Terms and Privacy Policy'));
      await tester.pumpAndSettle();

      await tester.enterText(fields.at(1), '${'a' * 65}@example.com');
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.requestOtpCalls, 0);

      final total256 =
          '${'a' * 64}@${'b' * 60}.${'c' * 60}.${'d' * 60}.efgh.com';
      await tester.enterText(fields.at(1), total256);
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pumpAndSettle();
      expect(
        find.text('Enter a valid email or Cambodian phone number.'),
        findsOneWidget,
      );
      expect(fakeRepo.requestOtpCalls, 0);

      await tester.enterText(fields.at(1), "o'connor@example.com");
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pumpAndSettle();
      expect(fakeRepo.requestOtpCalls, 1);
      expect(fakeRepo.lastRegisterRequest?.identifier, "o'connor@example.com");
      expect(
        fakeRepo.lastRegisterRequest?.verificationChannel,
        OtpChannel.email,
      );
    },
  );
}
