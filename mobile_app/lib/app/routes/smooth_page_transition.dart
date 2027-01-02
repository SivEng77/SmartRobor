import 'package:flutter/widgets.dart';
import 'package:get/get.dart';

/// Transition styles used across the entry-to-login journey.
enum SmoothTransitionStyle { fadeLift, horizontalFade }

/// Eased route transition pairing gentle motion with fade and outgoing depth.
class SmoothPageTransition extends CustomTransition {
  // GetX's CustomTransition has no const constructor, so this subclass cannot be const.
  SmoothPageTransition(this.style);

  final SmoothTransitionStyle style;

  @override
  Widget buildTransition(
    BuildContext context,
    Curve? curve,
    Alignment? alignment,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    // Bypass route motion when the platform requests reduced animations.
    if (MediaQuery.disableAnimationsOf(context)) {
      return child;
    }

    final effectiveCurve = curve ?? Curves.easeOutCubic;
    final primaryMotion = CurvedAnimation(
      parent: animation,
      curve: effectiveCurve,
      reverseCurve: Curves.easeInCubic,
    );
    // Symmetric forward/reverse intervals keep fade crisp without leaving transparent tail frames.
    final primaryFade = CurvedAnimation(
      parent: animation,
      curve: const Interval(0.0, 0.85, curve: Curves.easeOut),
      reverseCurve: const Interval(0.15, 1.0, curve: Curves.easeIn),
    );
    final secondaryMotion = CurvedAnimation(
      parent: secondaryAnimation,
      curve: Curves.easeOutCubic,
      reverseCurve: Curves.easeInCubic,
    );

    switch (style) {
      case SmoothTransitionStyle.fadeLift:
        return ScaleTransition(
          scale: Tween<double>(begin: 1.0, end: 0.985).animate(secondaryMotion),
          child: FadeTransition(
            opacity: primaryFade,
            child: SlideTransition(
              position: Tween<Offset>(
                begin: const Offset(0, 0.03),
                end: Offset.zero,
              ).animate(primaryMotion),
              child: ScaleTransition(
                scale: Tween<double>(
                  begin: 0.98,
                  end: 1.0,
                ).animate(primaryMotion),
                child: child,
              ),
            ),
          ),
        );
      case SmoothTransitionStyle.horizontalFade:
        return SlideTransition(
          position: Tween<Offset>(
            begin: Offset.zero,
            end: const Offset(-0.04, 0),
          ).animate(secondaryMotion),
          child: FadeTransition(
            opacity: primaryFade,
            child: SlideTransition(
              position: Tween<Offset>(
                begin: const Offset(0.08, 0),
                end: Offset.zero,
              ).animate(primaryMotion),
              child: child,
            ),
          ),
        );
    }
  }
}
