import 'dart:ui' show ImageFilter;
import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';

/// Floating glass-pill bottom navigation bar with an expanding 3-action radial
/// arc menu (`Shop`, `New` lightbulb+, `Lists` box checklist) matching the UI.
class HomeBottomNav extends StatelessWidget {
  const HomeBottomNav({
    super.key,
    required this.selectedIndex,
    required this.isMenuOpen,
    required this.homeLabel,
    required this.profileLabel,
    required this.shopLabel,
    required this.newLabel,
    required this.listsLabel,
    required this.onTabSelected,
    required this.onCenterTap,
    required this.onDismissMenu,
    required this.onShopTap,
    required this.onNewTap,
    required this.onListsTap,
  });

  final int selectedIndex;
  final bool isMenuOpen;
  final String homeLabel;
  final String profileLabel;
  final String shopLabel;
  final String newLabel;
  final String listsLabel;
  final ValueChanged<int> onTabSelected;
  final VoidCallback onCenterTap;
  final VoidCallback onDismissMenu;
  final VoidCallback onShopTap;
  final VoidCallback onNewTap;
  final VoidCallback onListsTap;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final duration = disableAnimations
        ? Duration.zero
        : const Duration(milliseconds: 220);

    return SafeArea(
      top: false,
      child: Center(
        heightFactor: 1.0,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 440),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(21, 0, 21, 14),
            child: SizedBox(
              height: 208,
              child: Stack(
                alignment: Alignment.bottomCenter,
                clipBehavior: Clip.none,
                children: [
                  // 3 radial floating action bubbles: Shop (left), New (center top), Lists (right)
                  _FloatingArcBubble(
                    visible: isMenuOpen,
                    duration: duration,
                    targetOffset: const Offset(-80, -64),
                    iconWidget: const Icon(
                      Icons.storefront_outlined,
                      size: 24,
                      color: AppColors.primaryBlue,
                    ),
                    label: shopLabel,
                    onTap: onShopTap,
                  ),
                  _FloatingArcBubble(
                    visible: isMenuOpen,
                    duration: duration,
                    targetOffset: const Offset(0, -106),
                    iconWidget: const SizedBox(
                      width: 24,
                      height: 24,
                      child: CustomPaint(painter: _NewBulbPlusPainter()),
                    ),
                    label: newLabel,
                    isBrightWhite: true,
                    onTap: onNewTap,
                  ),
                  _FloatingArcBubble(
                    visible: isMenuOpen,
                    duration: duration,
                    targetOffset: const Offset(80, -64),
                    iconWidget: const SizedBox(
                      width: 24,
                      height: 24,
                      child: CustomPaint(painter: _ListsBoxPainter()),
                    ),
                    label: listsLabel,
                    onTap: onListsTap,
                  ),

                  // Bottom translucent pill nav bar
                  Container(
                    height: 64,
                    decoration: BoxDecoration(
                      color: const Color(0xF5F6F9FD),
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(
                        color: Colors.white.withValues(alpha: 0.95),
                        width: 1.2,
                      ),
                      boxShadow: [
                        BoxShadow(
                          color: AppColors.darkNavy.withValues(alpha: 0.11),
                          blurRadius: 20,
                          offset: const Offset(0, 8),
                        ),
                      ],
                    ),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(999),
                      child: BackdropFilter(
                        filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
                        child: Row(
                          children: [
                            Expanded(
                              child: _NavTabButton(
                                icon: Icons.home_outlined,
                                label: homeLabel,
                                isSelected: selectedIndex == 0,
                                onTap: () => onTabSelected(0),
                              ),
                            ),
                            const SizedBox(width: 68),
                            Expanded(
                              child: _NavTabButton(
                                icon: Icons.person_outline_rounded,
                                label: profileLabel,
                                isSelected: selectedIndex == 1,
                                onTap: () => onTabSelected(1),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),

                  // Overlapping center action button (^ closed / frosted blue X open)
                  Positioned(
                    bottom: 26,
                    child: Semantics(
                      button: true,
                      label: isMenuOpen ? 'Close menu' : 'Quick actions',
                      child: Material(
                        color: Colors.transparent,
                        shape: const CircleBorder(),
                        child: InkWell(
                          customBorder: const CircleBorder(),
                          onTap: onCenterTap,
                          child: AnimatedContainer(
                            duration: duration,
                            curve: Curves.easeOutCubic,
                            width: 60,
                            height: 60,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              gradient: isMenuOpen
                                  ? const LinearGradient(
                                      begin: Alignment.topLeft,
                                      end: Alignment.bottomRight,
                                      colors: [
                                        Color(0xD9B5CBFA),
                                        Color(0xE68FB2F2),
                                      ],
                                    )
                                  : const LinearGradient(
                                      begin: Alignment.topLeft,
                                      end: Alignment.bottomRight,
                                      colors: [
                                        Color(0xFF1D74F5),
                                        Color(0xFF0052C2),
                                      ],
                                    ),
                              border: Border.all(
                                color: AppColors.surfaceWhite,
                                width: 3.5,
                              ),
                              boxShadow: [
                                BoxShadow(
                                  color: AppColors.primaryBlue.withValues(
                                    alpha: isMenuOpen ? 0.28 : 0.34,
                                  ),
                                  blurRadius: 18,
                                  offset: const Offset(0, 6),
                                ),
                              ],
                            ),
                            child: AnimatedSwitcher(
                              duration: duration,
                              transitionBuilder: (child, animation) =>
                                  RotationTransition(
                                    turns: Tween<double>(
                                      begin: 0.75,
                                      end: 1.0,
                                    ).animate(animation),
                                    child: FadeTransition(
                                      opacity: animation,
                                      child: child,
                                    ),
                                  ),
                              child: Icon(
                                isMenuOpen
                                    ? Icons.close_rounded
                                    : Icons.keyboard_arrow_up_rounded,
                                key: ValueKey(isMenuOpen ? 'close' : 'open'),
                                color: AppColors.surfaceWhite,
                                size: isMenuOpen ? 26 : 30,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _FloatingArcBubble extends StatelessWidget {
  const _FloatingArcBubble({
    required this.visible,
    required this.duration,
    required this.targetOffset,
    required this.iconWidget,
    required this.label,
    required this.onTap,
    this.isBrightWhite = false,
  });

  final bool visible;
  final Duration duration;
  final Offset targetOffset;
  final Widget iconWidget;
  final String label;
  final VoidCallback onTap;
  final bool isBrightWhite;

  @override
  Widget build(BuildContext context) {
    return Positioned(
      bottom: 24,
      child: IgnorePointer(
        ignoring: !visible,
        child: AnimatedSlide(
          duration: duration,
          curve: visible ? Curves.easeOutBack : Curves.easeInCubic,
          offset: visible
              ? Offset(targetOffset.dx / 64, targetOffset.dy / 64)
              : Offset.zero,
          child: AnimatedScale(
            duration: duration,
            curve: visible ? Curves.easeOutBack : Curves.easeInCubic,
            scale: visible ? 1.0 : 0.4,
            child: AnimatedOpacity(
              duration: duration,
              opacity: visible ? 1.0 : 0.0,
              child: Semantics(
                button: true,
                label: label,
                child: Material(
                  color: Colors.transparent,
                  shape: const CircleBorder(),
                  child: InkWell(
                    customBorder: const CircleBorder(),
                    onTap: onTap,
                    child: Container(
                      width: 64,
                      height: 64,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        gradient: LinearGradient(
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                          colors: isBrightWhite
                              ? [
                                  Colors.white,
                                  const Color(0xFFF6F9FF),
                                ]
                              : [
                                  Colors.white.withValues(alpha: 0.96),
                                  const Color(0xFFE3EDFE).withValues(alpha: 0.94),
                                ],
                        ),
                        border: Border.all(
                          color: Colors.white.withValues(alpha: 0.96),
                          width: 1.5,
                        ),
                        boxShadow: [
                          BoxShadow(
                            color: AppColors.primaryBlue.withValues(alpha: 0.16),
                            blurRadius: 16,
                            offset: const Offset(0, 6),
                          ),
                        ],
                      ),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          iconWidget,
                          const SizedBox(height: 2),
                          Text(
                            label,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.w700,
                              color: AppColors.darkNavy,
                              height: 1.1,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Crisp blue lightbulb with a small "+" badge on its upper-right (matching "New").
class _NewBulbPlusPainter extends CustomPainter {
  const _NewBulbPlusPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final stroke = Paint()
      ..color = AppColors.primaryBlue
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.085
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    // Bulb outline centered slightly left-down so the "+" sits cleanly top-right.
    final cx = s * 0.44;
    final cy = s * 0.44;
    final r = s * 0.25;
    final bulb = Path()
      ..addArc(
        Rect.fromCircle(center: Offset(cx, cy), radius: r),
        2.38,
        2.95,
      );
    // Right arc stops early so the "+" opens cleanly.
    canvas.drawPath(bulb, stroke);
    // Lower curve into stem
    canvas.drawArc(
      Rect.fromCircle(center: Offset(cx, cy), radius: r),
      0.10,
      0.66,
      false,
      stroke,
    );
    canvas.drawLine(
      Offset(cx - r * 0.56, cy + r * 0.78),
      Offset(cx - r * 0.44, s * 0.76),
      stroke,
    );
    canvas.drawLine(
      Offset(cx + r * 0.56, cy + r * 0.78),
      Offset(cx + r * 0.44, s * 0.76),
      stroke,
    );
    // Base bars
    canvas.drawLine(
      Offset(cx - s * 0.11, s * 0.77),
      Offset(cx + s * 0.11, s * 0.77),
      stroke,
    );
    canvas.drawLine(
      Offset(cx - s * 0.08, s * 0.89),
      Offset(cx + s * 0.08, s * 0.89),
      stroke,
    );

    // Small "+" badge top-right
    final px = s * 0.76;
    final py = s * 0.23;
    final arm = s * 0.12;
    canvas.drawLine(Offset(px - arm, py), Offset(px + arm, py), stroke);
    canvas.drawLine(Offset(px, py - arm), Offset(px, py + arm), stroke);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Crisp blue rounded-square checklist card matching "Lists".
class _ListsBoxPainter extends CustomPainter {
  const _ListsBoxPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final stroke = Paint()
      ..color = AppColors.primaryBlue
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.082
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    final box = RRect.fromRectAndRadius(
      Rect.fromLTWH(s * 0.12, s * 0.12, s * 0.76, s * 0.76),
      Radius.circular(s * 0.20),
    );
    canvas.drawRRect(box, stroke);

    // Row 1: check + line
    canvas.drawPath(
      Path()
        ..moveTo(s * 0.26, s * 0.37)
        ..lineTo(s * 0.33, s * 0.44)
        ..lineTo(s * 0.45, s * 0.31),
      stroke,
    );
    canvas.drawLine(
      Offset(s * 0.56, s * 0.37),
      Offset(s * 0.73, s * 0.37),
      stroke,
    );

    // Row 2: check + line
    canvas.drawPath(
      Path()
        ..moveTo(s * 0.26, s * 0.64)
        ..lineTo(s * 0.33, s * 0.71)
        ..lineTo(s * 0.45, s * 0.58),
      stroke,
    );
    canvas.drawLine(
      Offset(s * 0.56, s * 0.64),
      Offset(s * 0.73, s * 0.64),
      stroke,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _NavTabButton extends StatelessWidget {
  const _NavTabButton({
    required this.icon,
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = isSelected ? AppColors.primaryBlue : const Color(0xFF475569);
    return InkWell(
      borderRadius: BorderRadius.circular(999),
      onTap: onTap,
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 48),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 24, color: color),
            const SizedBox(height: 2),
            Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 12,
                fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
                color: color,
                height: 1.15,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
