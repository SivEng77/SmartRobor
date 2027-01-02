import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/auth/views/login_view.dart';
import 'package:mobile_app/main.dart';
import 'helpers/fake_login_repository.dart';

void main() {
  late FakeLoginRepository fakeRepo;

  setUp(() {
    fakeRepo = FakeLoginRepository();
    Get.put<LoginRepository>(fakeRepo, permanent: true);
  });

  tearDown(Get.reset);

  Future<void> pumpTransitionFrames(WidgetTester tester) async {
    for (var i = 0; i < 10; i++) {
      await tester.pump(const Duration(milliseconds: 50));
      expect(tester.takeException(), isNull);
    }
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  }

  testWidgets(
    'Login -> ForgotPassword -> Verification -> ResetPassword -> Back to Sign In keeps FocusNodes alive',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      // Reproduces the Samsung screenshot flow: enter phone & focus password on initial Login.
      final initialFields = find.byType(TextField);
      await tester.enterText(initialFields.at(0), '078841050');
      await tester.tap(initialFields.at(1));
      await tester.pump();

      await tester.tap(find.text('Forgot password?'));
      await pumpTransitionFrames(tester);

      await tester.enterText(find.byType(TextField), '078841050');
      await tester.tap(find.text('Send code'));
      await pumpTransitionFrames(tester);

      await tester.enterText(find.byType(TextField), '123456');
      await pumpTransitionFrames(tester);

      expect(find.text('Set new password'), findsOneWidget);
      await tester.tap(find.text('Back to sign in'));
      await pumpTransitionFrames(tester);

      expect(find.text('Welcome back'), findsOneWidget);
      final returnedFields = find.byType(TextField);
      await tester.tap(returnedFields.at(0));
      await tester.enterText(returnedFields.at(0), '078841050');
      await tester.tap(returnedFields.at(1));
      await tester.enterText(returnedFields.at(1), 'StrongPass8');
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.home);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Full password reset ending in PasswordChanged -> Back to Sign In -> Login stays crash-free',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Forgot password?'));
      await pumpTransitionFrames(tester);

      await tester.enterText(find.byType(TextField), 'owner@smartrobor.com');
      await tester.tap(find.text('Send code'));
      await pumpTransitionFrames(tester);

      await tester.enterText(find.byType(TextField), '123456');
      await pumpTransitionFrames(tester);

      final resetFields = find.byType(TextField);
      await tester.enterText(resetFields.at(0), 'NewStrongPass8');
      await tester.enterText(resetFields.at(1), 'NewStrongPass8');
      await tester.tap(find.text('Reset password'));
      await pumpTransitionFrames(tester);

      expect(find.text('Password Changed!'), findsOneWidget);
      await tester.tap(find.text('Back to sign in'));
      await pumpTransitionFrames(tester);

      final loginFields = find.byType(TextField);
      await tester.tap(loginFields.at(1));
      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pump();
      await tester.enterText(loginFields.at(0), 'owner@smartrobor.com');
      await tester.enterText(loginFields.at(1), 'NewStrongPass8');
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.home);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Login -> Register -> Verification -> Back -> Log in resets to single Login route without FocusNode error',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Create account'));
      await pumpTransitionFrames(tester);

      final regFields = find.byType(TextField);
      await tester.enterText(regFields.at(0), 'Sokha Chan');
      await tester.enterText(regFields.at(1), '078841050');
      await tester.enterText(regFields.at(2), 'StrongPass8');
      await tester.ensureVisible(
        find.text('I agree to the Terms and Privacy Policy'),
      );
      await tester.tap(find.text('I agree to the Terms and Privacy Policy'));
      await tester.ensureVisible(find.text('Create Account'));
      await tester.tap(find.text('Create Account'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.verification);
      await tester.tap(find.byTooltip('Back'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.register);
      await tester.ensureVisible(find.text('Log in'));
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.login);
      expect(find.byType(LoginView), findsOneWidget);

      final loginFields = find.byType(TextField);
      await tester.tap(loginFields.at(1));
      await tester.enterText(loginFields.at(0), '078841050');
      await tester.enterText(loginFields.at(1), 'StrongPass8');
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.home);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'OnboardingTour -> Login -> Home -> Sign Out -> Re-Login handles transitions cleanly',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.onboarding),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Next'));
      await pumpTransitionFrames(tester);
      await tester.tap(find.text('Skip'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.login);
      final loginFields = find.byType(TextField);
      await tester.enterText(loginFields.at(0), 'owner@smartrobor.com');
      await tester.enterText(loginFields.at(1), 'StrongPass8');
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.home);
      await tester.tap(find.text('Sign out'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.login);
      final reloginFields = find.byType(TextField);
      await tester.tap(reloginFields.at(1));
      await tester.enterText(reloginFields.at(1), 'StrongPass8');
      await tester.tap(find.text('Log in'));
      await pumpTransitionFrames(tester);

      expect(Get.currentRoute, AppRoutes.home);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Rapid Login <-> Register <-> ForgotPassword switching with active focus throws zero errors',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.login),
      );
      await tester.pumpAndSettle();

      for (var i = 0; i < 2; i++) {
        await tester.tap(find.byType(TextField).at(1));
        await tester.pump();
        await tester.tap(find.text('Create account'));
        await pumpTransitionFrames(tester);

        await tester.tap(find.byType(TextField).at(2));
        await tester.pump();
        await tester.ensureVisible(find.text('Log in'));
        await tester.tap(find.text('Log in'));
        await pumpTransitionFrames(tester);

        await tester.tap(find.text('Forgot password?'));
        await pumpTransitionFrames(tester);
        await tester.tap(find.byType(TextField));
        await tester.pump();
        await tester.tap(find.byTooltip('Back'));
        await pumpTransitionFrames(tester);
      }

      final finalFields = find.byType(TextField);
      await tester.tap(finalFields.at(0));
      await tester.enterText(finalFields.at(0), '078841050');
      await tester.tap(finalFields.at(1));
      await tester.enterText(finalFields.at(1), 'StrongPass8');
      expect(tester.takeException(), isNull);
    },
  );
}
