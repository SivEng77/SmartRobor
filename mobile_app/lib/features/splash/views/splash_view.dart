import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/splash_view_model.dart';

class SplashView extends GetView<SplashViewModel> {
  const SplashView({super.key});

  @override
  Widget build(BuildContext context) {
    // Accessing controller ensures GetView triggers binding lifecycle cleanly.
    controller;
    return Scaffold(
      body: GradientBackground(
        child: Center(
          child: Image.asset(
            AppAssets.logo,
            width: 220,
            fit: BoxFit.contain,
          ),
        ),
      ),
    );
  }
}
