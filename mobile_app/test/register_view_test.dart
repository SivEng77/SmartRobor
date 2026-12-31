import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/core/services/app_preferences_service.dart';
import 'package:mobile_app/features/auth/widgets/login_gradient_button.dart';
import 'package:mobile_app/main.dart';

void main() {
  tearDown(Get.reset);

  testWidgets('Register renders all elements matching the reference layout', (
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
    expect(find.text('Your full name'), findsOneWidget);
    expect(find.text('Business email or phone number'), findsOneWidget);
    expect(find.text('you@business.com'), findsOneWidget);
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
    'Register validates fields, requires terms agreement, and toggles password',
    (tester) async {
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

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'S');
      await tester.enterText(fields.at(1), 'bad');
      await tester.enterText(fields.at(2), '123456');
      await tester.ensureVisible(find.text('Create Account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Create Account'));
      await tester.pumpAndSettle();

      expect(
        find.text('Full name must be at least 2 characters.'),
        findsOneWidget,
      );
      expect(
        find.text('Enter a valid email address or phone number.'),
        findsOneWidget,
      );
      expect(
        find.text('Password must be at least 8 characters.'),
        findsOneWidget,
      );

      // Toggle password visibility.
      expect(tester.widget<TextField>(fields.at(2)).obscureText, isTrue);
      await tester.ensureVisible(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pumpAndSettle();
      expect(tester.widget<TextField>(fields.at(2)).obscureText, isFalse);

      // Fill valid values, check terms, and submit.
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
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();

      expect(
        Get.find<AppPreferencesService>().rememberedIdentifier.value,
        'sokha@smartrobor.com',
      );

      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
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
}
