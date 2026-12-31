import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';
import '../models/login_request_model.dart';

/// Outlined social authentication button for Google and Telegram.
class SocialLoginButton extends StatelessWidget {
  const SocialLoginButton({
    super.key,
    required this.provider,
    required this.label,
    required this.onPressed,
    this.isLoading = false,
  });

  final SocialAuthProvider provider;
  final String label;
  final VoidCallback? onPressed;
  final bool isLoading;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.surfaceWhite,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: isLoading ? null : onPressed,
        child: Ink(
          decoration: BoxDecoration(
            color: AppColors.surfaceWhite,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: AppColors.cardBorder, width: 1.0),
          ),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 54),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (isLoading)
                    const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2.0,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          AppColors.primaryBlue,
                        ),
                      ),
                    )
                  else if (provider == SocialAuthProvider.google)
                    const SizedBox(
                      width: 20,
                      height: 20,
                      child: CustomPaint(painter: _GoogleLogoPainter()),
                    )
                  else
                    const SizedBox(
                      width: 22,
                      height: 22,
                      child: CustomPaint(painter: _TelegramLogoPainter()),
                    ),
                  const SizedBox(width: 10),
                  Flexible(
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 15.5,
                        fontWeight: FontWeight.w700,
                        height: 1.25,
                        color: AppColors.darkNavy,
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

class _GoogleLogoPainter extends CustomPainter {
  const _GoogleLogoPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final outerRadius = size.width / 2;
    final stroke = size.width * 0.21;
    final radius = (size.width - stroke) / 2;
    final rect = Rect.fromCircle(center: center, radius: radius);

    canvas.save();
    canvas.clipPath(
      Path()..addOval(Rect.fromCircle(center: center, radius: outerRadius)),
    );

    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.butt;

    // Blue right arc
    paint.color = const Color(0xFF4285F4);
    canvas.drawArc(rect, -0.18, 1.28, false, paint);

    // Green bottom arc
    paint.color = const Color(0xFF34A853);
    canvas.drawArc(rect, 1.05, 1.40, false, paint);

    // Yellow left arc
    paint.color = const Color(0xFFFBBC05);
    canvas.drawArc(rect, 2.40, 1.42, false, paint);

    // Red top arc
    paint.color = const Color(0xFFEA4335);
    canvas.drawArc(rect, 3.78, 1.77, false, paint);

    // Horizontal blue bar of the "G"
    final barPaint = Paint()
      ..color = const Color(0xFF4285F4)
      ..style = PaintingStyle.fill;
    final barHeight = stroke * 0.96;
    canvas.drawRect(
      Rect.fromLTWH(
        center.dx,
        center.dy - barHeight / 2,
        outerRadius,
        barHeight,
      ),
      barPaint,
    );

    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _TelegramLogoPainter extends CustomPainter {
  const _TelegramLogoPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final center = Offset(s / 2, s / 2);

    canvas.drawCircle(
      center,
      s / 2,
      Paint()..color = AppColors.telegramBlue,
    );

    // Crisp folded paper-plane silhouette aligned slightly right-of-center.
    final plane = Path()
      ..moveTo(s * 0.21, s * 0.50)
      ..lineTo(s * 0.74, s * 0.29)
      ..lineTo(s * 0.65, s * 0.73)
      ..lineTo(s * 0.48, s * 0.60)
      ..lineTo(s * 0.39, s * 0.67)
      ..lineTo(s * 0.40, s * 0.55)
      ..close();

    canvas.drawPath(plane, Paint()..color = AppColors.surfaceWhite);

    final fold = Path()
      ..moveTo(s * 0.40, s * 0.55)
      ..lineTo(s * 0.67, s * 0.36)
      ..lineTo(s * 0.48, s * 0.60)
      ..close();

    canvas.drawPath(
      fold,
      Paint()..color = const Color(0xFFD6ECFA),
    );

    // Small inner shadow line keeps the wing crisp at small dp sizes.
    canvas.drawLine(
      Offset(s * 0.40, s * 0.55),
      Offset(s * 0.48, s * 0.60),
      Paint()
        ..color = AppColors.telegramBlue.withValues(alpha: 0.2)
        ..strokeWidth = math.max(0.6, s * 0.025),
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
