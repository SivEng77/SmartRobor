import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/main.dart';

void main() {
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
      await tester.tap(find.text('ភាសាខ្មែរ'));
      await tester.pumpAndSettle();
      expect(find.text('បន្ទាប់'), findsOneWidget);

      // Switch back to English and proceed to the 4-screen tour.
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
}
