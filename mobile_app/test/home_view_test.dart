import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:mobile_app/app/routes/app_routes.dart';
import 'package:mobile_app/main.dart';

void main() {
  tearDown(Get.reset);

  testWidgets('Home renders all elements matching the reference design', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.home));
    await tester.pumpAndSettle();

    expect(find.text('6'), findsOneWidget);
    expect(find.textContaining('Lang'), findsOneWidget);
    expect(find.text('Let’s build your business.'), findsOneWidget);
    expect(find.text('Plan smarter.'), findsOneWidget);
    expect(find.text('Turn your idea into\na business.'), findsOneWidget);
    expect(find.text('Start AI plan'), findsOneWidget);
    expect(find.text('Your business'), findsOneWidget);
    expect(find.text('View plan'), findsOneWidget);
    expect(find.text('Rumdol Coffee'), findsOneWidget);
    expect(find.text('Phnom Penh · Café'), findsOneWidget);
    expect(find.text('Planning'), findsOneWidget);
    expect(find.text('Estimated capital'), findsOneWidget);
    expect(find.text(r'$30,000'), findsOneWidget);
    expect(find.text('Monthly profit'), findsOneWidget);
    expect(find.text(r'$2,280'), findsOneWidget);
    expect(find.text('Launch progress'), findsOneWidget);
    expect(find.text('33%'), findsOneWidget);
    expect(find.text('Business tools'), findsOneWidget);
    expect(find.text('Finance'), findsOneWidget);
    expect(find.text('Compare'), findsOneWidget);
    expect(find.text('Report'), findsOneWidget);
    expect(find.text('Health'), findsOneWidget);
    expect(find.text('Home'), findsOneWidget);
    expect(find.text('Profile'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Center action button expands radial Shop, New, Lists arc menu', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 892);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const SmartRoborApp(initialRoute: AppRoutes.home));
    await tester.pumpAndSettle();

    // Verify bell icon is pinned on the right side of the top bar.
    final bellX = tester
        .getTopRight(find.byIcon(Icons.notifications_none_rounded))
        .dx;
    expect(bellX, greaterThan(300.0));

    // Tap center ^ button to open radial arc menu.
    await tester.tap(find.byIcon(Icons.keyboard_arrow_up_rounded));
    await tester.pumpAndSettle();

    expect(find.byIcon(Icons.close_rounded), findsOneWidget);
    expect(find.text('Shop'), findsOneWidget);
    expect(find.text('New'), findsOneWidget);
    expect(find.text('Lists'), findsOneWidget);

    // Tap close X button to collapse menu cleanly.
    await tester.tap(find.byIcon(Icons.close_rounded));
    await tester.pumpAndSettle();
    expect(find.byIcon(Icons.keyboard_arrow_up_rounded), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'Compact 360dp Khmer and narrow 320dp Home render without overflow',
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

      Get.offAllNamed<void>(AppRoutes.home);
      await tester.pumpAndSettle();

      expect(find.text('តោះកសាងអាជីវកម្មរបស់អ្នក។'), findsOneWidget);
      expect(find.text('Rumdol Coffee'), findsOneWidget);
      expect(tester.takeException(), isNull);

      tester.view.physicalSize = const Size(320, 640);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    },
  );
}
