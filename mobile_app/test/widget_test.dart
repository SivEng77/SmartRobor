import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';
import 'package:mobile_app/features/onboarding/widgets/language_option_card.dart';
import 'package:mobile_app/main.dart';
import 'helpers/fake_login_repository.dart';

void main() {
  setUp(() {
    Get.put<LoginRepository>(FakeLoginRepository(), permanent: true);
  });

  tearDown(Get.reset);

  testWidgets('Splash navigates to Onboarding after delay', (tester) async {
    await tester.pumpWidget(const SmartRoborApp());

    // Splash renders logo.png asset first.
    expect(find.byType(Image), findsOneWidget);
    expect(find.text('Connect and grow together'), findsNothing);

    // Advance past SplashViewModel default 1800ms timer.
    await tester.pump(const Duration(milliseconds: 1900));
    await tester.pumpAndSettle();

    expect(find.text('Connect and grow together'), findsOneWidget);
    expect(find.text('English'), findsOneWidget);
    expect(find.text('ភាសាខ្មែរ'), findsOneWidget);
    expect(find.text('Next'), findsOneWidget);
  });

  testWidgets(
    'Onboarding switches language and navigates through all 4 tour screens',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.onboarding),
      );
      await tester.pumpAndSettle();

      // Switch to Khmer and verify localized button text updates reactively.
      await tester.ensureVisible(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      expect(find.text('បន្ទាប់'), findsOneWidget);

      // Switch back to English and proceed to the 4-screen tour.
      await tester.ensureVisible(find.text('English'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('English'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();

      // Screen 1 of 4
      expect(find.text('Plan Your Business\nwith reliable AI'), findsOneWidget);
      expect(find.text('Skip to Homepage'), findsOneWidget);

      // Screen 2 of 4
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Create a Roadmap\nto Launch'), findsOneWidget);
      expect(find.text('Back'), findsOneWidget);

      // Screen 3 of 4
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Open Your Shop\nand Reach Customers'), findsOneWidget);

      // Screen 4 of 4
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Track Sales\nand Grow'), findsOneWidget);
      expect(find.text('Get Started'), findsOneWidget);

      // Back returns to Screen 3 of 4
      await tester.tap(find.text('Back'));
      await tester.pumpAndSettle();
      expect(find.text('Open Your Shop\nand Reach Customers'), findsOneWidget);
    },
  );

  testWidgets(
    'Compact viewport renders Khmer copy and enlarged controls without overflow',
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
      expect(tester.takeException(), isNull);

      final cardSize = tester.getSize(find.byType(LanguageOptionCard).first);
      expect(cardSize.height, greaterThanOrEqualTo(72.0));

      // Navigate into the Khmer 4-screen tour.
      await tester.tap(find.text('បន្ទាប់'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      // Verify the top-bar logo renders at the legible 48 dp target height.
      final topLogoSize = tester.getSize(find.byType(Image).first);
      expect(topLogoSize.height, 48.0);

      // Step through remaining Khmer tour slides to verify _PagedBottomActions.
      await tester.tap(find.text('បន្ទាប់'));
      await tester.pumpAndSettle();
      expect(find.text('ត្រឡប់ក្រោយ'), findsOneWidget);
      expect(tester.takeException(), isNull);

      await tester.tap(find.text('បន្ទាប់'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      await tester.tap(find.text('បន្ទាប់'));
      await tester.pumpAndSettle();
      expect(find.text('ចាប់ផ្តើម'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Tour PageView swipe animates smoothly and respects disableAnimations',
    (tester) async {
      await tester.pumpWidget(const SmartRoborApp());
      // Let Splash FadeSlideEntrance run partway, then complete transition into Onboarding.
      await tester.pump(const Duration(milliseconds: 300));
      expect(tester.takeException(), isNull);
      await tester.pump(const Duration(milliseconds: 1600));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Skip to Homepage'), findsOneWidget);

      // Swipe left on the tour PageView to exercise AnimatedBuilder parallax and action morph.
      await tester.drag(find.byType(PageView), const Offset(-400, 0));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 120));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();

      expect(find.text('Create a Roadmap\nto Launch'), findsOneWidget);
      expect(find.text('Back'), findsOneWidget);
      expect(tester.takeException(), isNull);

      // Verify animations can be disabled via platform accessibility setting.
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          const FakeAccessibilityFeatures(disableAnimations: true);
      addTearDown(
        tester.platformDispatcher.clearAccessibilityFeaturesTestValue,
      );
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Open Your Shop\nand Reach Customers'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Onboarding animations settle cleanly and dot indicator navigates between tour pages',
    (tester) async {
      await tester.pumpWidget(
        const SmartRoborApp(initialRoute: AppRoutes.onboarding),
      );
      // Sample mid-entrance frames to ensure staggered animations never throw or overflow.
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.takeException(), isNull);
      await tester.pump(const Duration(milliseconds: 250));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      expect(find.text('បន្ទាប់'), findsOneWidget);

      await tester.ensureVisible(find.text('English'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('English'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Next'));
      await tester.pump(const Duration(milliseconds: 120));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();

      // Jump via dot indicator to page 3 and confirm mid-scroll transition settles cleanly.
      await tester.tap(find.byKey(const ValueKey('onboarding_dot_2')));
      await tester.pump(const Duration(milliseconds: 160));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();
      expect(find.text('Open Your Shop\nand Reach Customers'), findsOneWidget);
      expect(find.text('Back'), findsOneWidget);

      // Verify dot navigation also works cleanly when platform animations are disabled.
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          const FakeAccessibilityFeatures(disableAnimations: true);
      addTearDown(
        tester.platformDispatcher.clearAccessibilityFeaturesTestValue,
      );
      await tester.tap(find.byKey(const ValueKey('onboarding_dot_3')));
      await tester.pumpAndSettle();
      expect(find.text('Track Sales\nand Grow'), findsOneWidget);
      expect(find.text('Get Started'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Splash -> First Onboarding -> Tour -> Login transitions smoothly end-to-end',
    (tester) async {
      tester.view.physicalSize = const Size(412, 892);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(const SmartRoborApp());
      // Advance past Splash delay and sample mid-transition frames into Onboarding.
      await tester.pump(const Duration(milliseconds: 1900));
      await tester.pump(const Duration(milliseconds: 120));
      expect(tester.takeException(), isNull);
      await tester.pump(const Duration(milliseconds: 200));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();

      expect(Get.currentRoute, AppRoutes.onboarding);
      expect(find.text('Connect and grow together'), findsOneWidget);

      await tester.tap(find.text('Next'));
      await tester.pump(const Duration(milliseconds: 150));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();
      expect(Get.currentRoute, AppRoutes.onboardingTour);

      // Step through all 4 tour pages and finish at Login with mid-transition frames.
      for (var i = 0; i < 3; i++) {
        await tester.tap(find.text('Next'));
        await tester.pumpAndSettle();
      }
      expect(find.text('Get Started'), findsOneWidget);
      await tester.tap(find.text('Get Started'));
      await tester.pump(const Duration(milliseconds: 120));
      expect(tester.takeException(), isNull);
      await tester.pump(const Duration(milliseconds: 220));
      expect(tester.takeException(), isNull);
      await tester.pumpAndSettle();

      expect(Get.currentRoute, AppRoutes.login);
      expect(find.text('Welcome back'), findsOneWidget);
      expect(find.text('Log in'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}
