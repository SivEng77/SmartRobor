import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/splash_view_model.dart';

class SplashView extends GetView<SplashViewModel> {
  const SplashView({super.key});

  @override
  Widget build(BuildContext context) {
    // Accessing controller ensures GetView triggers binding lifecycle cleanly.
    controller;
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
