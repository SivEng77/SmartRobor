import 'dart:ui' show lerpDouble;
import 'package:flutter/widgets.dart';

/// Reusable fade + vertical slide (and optional scale) entrance animation.
/// Respects [MediaQuery.disableAnimationsOf] automatically.
class FadeSlideEntrance extends StatefulWidget {
  const FadeSlideEntrance({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.duration = const Duration(milliseconds: 360),
    this.offsetY = 16.0,
    this.beginScale = 1.0,
    this.curve = Curves.easeOutCubic,
  });

  final Widget child;
  final Duration delay;
  final Duration duration;
  final double offsetY;
  final double beginScale;
  final Curve curve;

  @override
  State<FadeSlideEntrance> createState() => _FadeSlideEntranceState();
}

class _FadeSlideEntranceState extends State<FadeSlideEntrance>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _animation;
  bool _started = false;

  @override
  void initState() {
    super.initState();
    final totalMs =
        widget.delay.inMilliseconds + widget.duration.inMilliseconds;
    _controller = AnimationController(
      vsync: this,
      duration: Duration(milliseconds: totalMs),
    );
    // Use Interval instead of Timer to avoid pending-timer leaks on early dispose and in widget tests.
    final start = totalMs == 0
        ? 0.0
        : (widget.delay.inMilliseconds / totalMs).clamp(0.0, 0.99);
    _animation = CurvedAnimation(
      parent: _controller,
      curve: Interval(start, 1.0, curve: widget.curve),
    );
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final totalMs =
        widget.delay.inMilliseconds + widget.duration.inMilliseconds;
    if (MediaQuery.disableAnimationsOf(context) || totalMs == 0) {
      _controller.value = 1.0;
      _started = true;
      return;
    }
    if (!_started) {
      _started = true;
      _controller.forward();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _animation,
      child: widget.child,
      builder: (context, child) {
        final value = _animation.value;
        Widget current = Transform.translate(
          offset: Offset(0, widget.offsetY * (1.0 - value)),
          child: child,
        );
        if (widget.beginScale != 1.0) {
          current = Transform.scale(
            scale: lerpDouble(widget.beginScale, 1.0, value)!,
            child: current,
          );
        }
        return Opacity(opacity: value.clamp(0.0, 1.0), child: current);
      },
    );
  }
}
