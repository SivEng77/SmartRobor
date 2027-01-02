import 'dart:async';
import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/splash_view_model.dart';

class SplashView extends StatefulWidget {
  const SplashView({super.key});

  @override
  State<SplashView> createState() => _SplashViewState();
}

class _SplashViewState extends State<SplashView> {
  late final SplashViewModel controller;
  bool _precached = false;

  @override
  void initState() {
    super.initState();
    // Resolving controller eagerly ensures SplashBinding triggers timer lifecycle cleanly.
    controller = Get.find<SplashViewModel>();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_precached) return;
    _precached = true;
    // Decode onboarding1 during the 1800ms splash so the first onboarding page avoids PNG decode jank.
    unawaited(
      precacheImage(
        const AssetImage(AppAssets.onboarding1),
        context,
      ).catchError((_) {}),
    );
    unawaited(
      precacheImage(
        const AssetImage(AppAssets.onboarding2),
        context,
      ).catchError((_) {}),
    );
  }

  @override
  Widget build(BuildContext context) {
    // Scales proportionally across compact and large phones while capping width on tablets.
    final logoWidth = (MediaQuery.sizeOf(context).width * 0.58).clamp(
      200.0,
      260.0,
    );
    return Scaffold(
      body: GradientBackground(
        child: Center(
          child: FadeSlideEntrance(
            duration: const Duration(milliseconds: 650),
            offsetY: 12,
            beginScale: 0.88,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 32),
              child: Image.asset(
                AppAssets.logo,
                width: logoWidth,
                fit: BoxFit.contain,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
