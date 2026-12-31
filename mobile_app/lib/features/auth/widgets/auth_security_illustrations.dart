import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';

/// Vector illustration matching the Forgot Password lock/phone design.
class ForgotPasswordIllustration extends StatelessWidget {
  const ForgotPasswordIllustration({super.key, required this.height});

  final double height;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: 'Password reset illustration',
      child: SizedBox(
        width: height * 1.12,
        height: height,
        child: const CustomPaint(painter: _ForgotPasswordPainter()),
      ),
    );
  }
}

/// Vector illustration matching the Verification envelope/OTP phone design.
class VerificationIllustration extends StatelessWidget {
  const VerificationIllustration({super.key, required this.height});

  final double height;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: 'Verification code illustration',
      child: SizedBox(
        width: height * 1.12,
        height: height,
        child: const CustomPaint(painter: _VerificationPainter()),
      ),
    );
  }
}

/// Vector illustration matching the Set New Password open-lock design.
class SetNewPasswordIllustration extends StatelessWidget {
  const SetNewPasswordIllustration({super.key, required this.height});

  final double height;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: 'Set new password illustration',
      child: SizedBox(
        width: height * 1.12,
        height: height,
        child: const CustomPaint(painter: _SetNewPasswordPainter()),
      ),
    );
  }
}

/// Vector illustration matching the Password Changed success design.
class PasswordChangedIllustration extends StatelessWidget {
  const PasswordChangedIllustration({super.key, required this.height});

  final double height;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: 'Password changed illustration',
      child: SizedBox(
        width: height * 1.12,
        height: height,
        child: const CustomPaint(painter: _PasswordChangedPainter()),
      ),
    );
  }
}

const Color _kNavyOutline = Color(0xFF182848);
const Color _kIllustrationBlue = Color(0xFF1E66F5);
const Color _kBackdropCircle = Color(0xFFEDF3FC);
const Color _kGroundShadow = Color(0xFFD9E4F7);
const Color _kAmberAccent = Color(0xFFFFA812);
const Color _kDotPillFill = Color(0xFFEBF2FE);

class _ForgotPasswordPainter extends CustomPainter {
  const _ForgotPasswordPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = math.min(size.width / 1.12, size.height);
    final cx = size.width / 2;
    final cy = size.height / 2;

    // Circular soft backdrop
    canvas.drawCircle(
      Offset(cx, cy + s * 0.01),
      s * 0.43,
      Paint()..color = _kBackdropCircle,
    );

    // Subtle ground ellipse shadow
    canvas.drawOval(
      Rect.fromCenter(
        center: Offset(cx, cy + s * 0.37),
        width: s * 0.60,
        height: s * 0.045,
      ),
      Paint()..color = _kGroundShadow,
    );

    // Smartphone body
    final phoneRect = Rect.fromCenter(
      center: Offset(cx, cy - s * 0.01),
      width: s * 0.40,
      height: s * 0.71,
    );
    final phoneRRect = RRect.fromRectAndRadius(
      phoneRect,
      Radius.circular(s * 0.06),
    );
    canvas.drawRRect(phoneRRect, Paint()..color = AppColors.surfaceWhite);
    canvas.drawRRect(
      phoneRRect,
      Paint()
        ..color = _kNavyOutline
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.025,
    );

    // Speaker notch
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, phoneRect.top + s * 0.055),
          width: s * 0.11,
          height: s * 0.019,
        ),
        Radius.circular(s * 0.01),
      ),
      Paint()..color = _kNavyOutline,
    );

    // Padlock shackle
    final shackleRect = Rect.fromCenter(
      center: Offset(cx, cy - s * 0.12),
      width: s * 0.125,
      height: s * 0.16,
    );
    canvas.drawArc(
      shackleRect,
      math.pi,
      math.pi,
      false,
      Paint()
        ..color = _kNavyOutline
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.032
        ..strokeCap = StrokeCap.round,
    );
    // Shackle vertical legs down into lock body
    final legPaint = Paint()
      ..color = _kNavyOutline
      ..strokeWidth = s * 0.032
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(
      Offset(cx - s * 0.0625, cy - s * 0.12),
      Offset(cx - s * 0.0625, cy - s * 0.075),
      legPaint,
    );
    canvas.drawLine(
      Offset(cx + s * 0.0625, cy - s * 0.12),
      Offset(cx + s * 0.0625, cy - s * 0.075),
      legPaint,
    );

    // Padlock body
    final lockRect = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(cx, cy - s * 0.005),
        width: s * 0.24,
        height: s * 0.195,
      ),
      Radius.circular(s * 0.042),
    );
    canvas.drawRRect(lockRect, Paint()..color = _kIllustrationBlue);

    // White keyhole
    canvas.drawCircle(
      Offset(cx, cy - s * 0.025),
      s * 0.026,
      Paint()..color = AppColors.surfaceWhite,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, cy + s * 0.015),
          width: s * 0.022,
          height: s * 0.062,
        ),
        Radius.circular(s * 0.01),
      ),
      Paint()..color = AppColors.surfaceWhite,
    );

    // Dots pill
    final dotPillCenter = Offset(cx, cy + s * 0.175);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: dotPillCenter,
          width: s * 0.275,
          height: s * 0.068,
        ),
        Radius.circular(s * 0.02),
      ),
      Paint()..color = _kDotPillFill,
    );
    final dotPaint = Paint()..color = _kIllustrationBlue;
    for (var i = -2; i <= 2; i++) {
      canvas.drawCircle(
        Offset(cx + i * s * 0.045, dotPillCenter.dy),
        s * 0.011,
        dotPaint,
      );
    }

    // Blue action bar button inside phone
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, cy + s * 0.27),
          width: s * 0.22,
          height: s * 0.052,
        ),
        Radius.circular(s * 0.026),
      ),
      Paint()..color = _kIllustrationBlue,
    );

    // Floating tilted envelope on bottom-left
    canvas.save();
    canvas.translate(cx - s * 0.27, cy + s * 0.115);
    canvas.rotate(-0.18);
    final envRect = RRect.fromRectAndRadius(
      Rect.fromCenter(center: Offset.zero, width: s * 0.22, height: s * 0.145),
      Radius.circular(s * 0.024),
    );
    canvas.drawRRect(envRect, Paint()..color = AppColors.surfaceWhite);
    canvas.drawRRect(
      envRect,
      Paint()
        ..color = _kIllustrationBlue
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.020,
    );
    final flap = Path()
      ..moveTo(-s * 0.095, -s * 0.052)
      ..lineTo(0, s * 0.012)
      ..lineTo(s * 0.095, -s * 0.052);
    canvas.drawPath(
      flap,
      Paint()
        ..color = _kIllustrationBlue
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.019
        ..strokeJoin = StrokeJoin.round,
    );
    canvas.restore();

    // Floating amber question mark badge on top-right
    final qCenter = Offset(cx + s * 0.27, cy - s * 0.21);
    canvas.drawCircle(qCenter, s * 0.10, Paint()..color = _kAmberAccent);
    final qPainter = TextPainter(
      text: TextSpan(
        text: '?',
        style: TextStyle(
          fontSize: s * 0.115,
          fontWeight: FontWeight.w800,
          color: AppColors.surfaceWhite,
          height: 1.0,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    qPainter.paint(
      canvas,
      Offset(qCenter.dx - qPainter.width / 2, qCenter.dy - qPainter.height / 2),
    );

    // Floating tilted amber key on bottom-right
    canvas.save();
    canvas.translate(cx + s * 0.30, cy + s * 0.185);
    canvas.rotate(0.72);
    final keyPaint = Paint()
      ..color = _kAmberAccent
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.032
      ..strokeCap = StrokeCap.round;
    canvas.drawCircle(Offset(-s * 0.075, 0), s * 0.052, keyPaint);
    canvas.drawLine(Offset(-s * 0.020, 0), Offset(s * 0.125, 0), keyPaint);
    canvas.drawLine(
      Offset(s * 0.068, 0),
      Offset(s * 0.068, s * 0.048),
      keyPaint,
    );
    canvas.drawLine(
      Offset(s * 0.112, 0),
      Offset(s * 0.112, s * 0.042),
      keyPaint,
    );
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _VerificationPainter extends CustomPainter {
  const _VerificationPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = math.min(size.width / 1.12, size.height);
    final cx = size.width / 2;
    final cy = size.height / 2;

    // Circular soft backdrop
    canvas.drawCircle(Offset(cx, cy), s * 0.45, Paint()..color = _kBackdropCircle);

    // Smartphone body
    final phoneRect = Rect.fromCenter(
      center: Offset(cx, cy + s * 0.01),
      width: s * 0.41,
      height: s * 0.72,
    );
    final phoneRRect = RRect.fromRectAndRadius(
      phoneRect,
      Radius.circular(s * 0.06),
    );
    canvas.drawRRect(phoneRRect, Paint()..color = AppColors.surfaceWhite);
    canvas.drawRRect(
      phoneRRect,
      Paint()
        ..color = _kNavyOutline
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.025,
    );

    // Speaker notch
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, phoneRect.top + s * 0.055),
          width: s * 0.11,
          height: s * 0.019,
        ),
        Radius.circular(s * 0.01),
      ),
      Paint()..color = _kNavyOutline,
    );

    // Outlined blue envelope icon inside phone
    final envRect = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(cx, cy - s * 0.105),
        width: s * 0.255,
        height: s * 0.175,
      ),
      Radius.circular(s * 0.024),
    );
    canvas.drawRRect(
      envRect,
      Paint()
        ..color = _kIllustrationBlue
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.016,
    );
    final flap = Path()
      ..moveTo(envRect.left + s * 0.012, envRect.top + s * 0.015)
      ..lineTo(cx, envRect.top + s * 0.095)
      ..lineTo(envRect.right - s * 0.012, envRect.top + s * 0.015);
    canvas.drawPath(
      flap,
      Paint()
        ..color = _kIllustrationBlue
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.016
        ..strokeJoin = StrokeJoin.round,
    );

    // 4 mini OTP boxes showing "4", "8", "2", "•"
    const labels = ['4', '8', '2', '•'];
    final boxW = s * 0.070;
    final boxH = s * 0.088;
    final gap = s * 0.016;
    final totalW = labels.length * boxW + (labels.length - 1) * gap;
    final startX = cx - totalW / 2;
    final boxY = cy + s * 0.105;

    for (var i = 0; i < labels.length; i++) {
      final bx = startX + i * (boxW + gap);
      final rect = RRect.fromRectAndRadius(
        Rect.fromLTWH(bx, boxY, boxW, boxH),
        Radius.circular(s * 0.014),
      );
      canvas.drawRRect(rect, Paint()..color = AppColors.surfaceWhite);
      canvas.drawRRect(
        rect,
        Paint()
          ..color = _kIllustrationBlue
          ..style = PaintingStyle.stroke
          ..strokeWidth = s * 0.0085,
      );
      final tp = TextPainter(
        text: TextSpan(
          text: labels[i],
          style: TextStyle(
            fontSize: s * 0.044,
            fontWeight: FontWeight.w700,
            color: _kNavyOutline,
            height: 1.0,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(
        canvas,
        Offset(bx + (boxW - tp.width) / 2, boxY + (boxH - tp.height) / 2),
      );
    }

    // Blue action bar button inside phone
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, cy + s * 0.27),
          width: s * 0.22,
          height: s * 0.052,
        ),
        Radius.circular(s * 0.026),
      ),
      Paint()..color = _kIllustrationBlue,
    );

    // Floating amber check badge on top-right of phone
    final badgeCenter = Offset(phoneRect.right + s * 0.025, phoneRect.top + s * 0.14);
    canvas.drawCircle(badgeCenter, s * 0.092, Paint()..color = _kAmberAccent);
    final check = Path()
      ..moveTo(badgeCenter.dx - s * 0.040, badgeCenter.dy + s * 0.002)
      ..lineTo(badgeCenter.dx - s * 0.010, badgeCenter.dy + s * 0.032)
      ..lineTo(badgeCenter.dx + s * 0.044, badgeCenter.dy - s * 0.028);
    canvas.drawPath(
      check,
      Paint()
        ..color = AppColors.surfaceWhite
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.024
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _SetNewPasswordPainter extends CustomPainter {
  const _SetNewPasswordPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = math.min(size.width / 1.12, size.height);
    final cx = size.width / 2;
    final cy = size.height / 2;

    // Circular soft backdrop
    canvas.drawCircle(
      Offset(cx, cy),
      s * 0.45,
      Paint()..color = _kBackdropCircle,
    );

    // Open padlock shackle (right leg lifted above lock body)
    final shacklePaint = Paint()
      ..color = _kNavyOutline
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.048
      ..strokeCap = StrokeCap.round;

    final shackleRect = Rect.fromCenter(
      center: Offset(cx, cy - s * 0.165),
      width: s * 0.215,
      height: s * 0.26,
    );
    canvas.drawArc(shackleRect, math.pi, math.pi * 0.90, false, shacklePaint);
    canvas.drawLine(
      Offset(cx - s * 0.1075, cy - s * 0.165),
      Offset(cx - s * 0.1075, cy - s * 0.055),
      shacklePaint,
    );

    // Blue padlock body
    final lockRRect = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(cx, cy + s * 0.045),
        width: s * 0.365,
        height: s * 0.295,
      ),
      Radius.circular(s * 0.06),
    );
    canvas.drawRRect(lockRRect, Paint()..color = _kIllustrationBlue);

    // White keyhole
    canvas.drawCircle(
      Offset(cx, cy + s * 0.015),
      s * 0.042,
      Paint()..color = AppColors.surfaceWhite,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, cy + s * 0.080),
          width: s * 0.032,
          height: s * 0.095,
        ),
        Radius.circular(s * 0.016),
      ),
      Paint()..color = AppColors.surfaceWhite,
    );

    // Password dots pill below lock
    _drawPasswordDotsPill(
      canvas,
      center: Offset(cx, cy + s * 0.30),
      width: s * 0.50,
      height: s * 0.105,
      s: s,
    );

    // Floating amber checkmark badge
    final badgeCenter = Offset(cx + s * 0.265, cy - s * 0.155);
    canvas.drawCircle(badgeCenter, s * 0.092, Paint()..color = _kAmberAccent);
    final check = Path()
      ..moveTo(badgeCenter.dx - s * 0.040, badgeCenter.dy + s * 0.002)
      ..lineTo(badgeCenter.dx - s * 0.010, badgeCenter.dy + s * 0.032)
      ..lineTo(badgeCenter.dx + s * 0.044, badgeCenter.dy - s * 0.028);
    canvas.drawPath(
      check,
      Paint()
        ..color = AppColors.surfaceWhite
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.024
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _PasswordChangedPainter extends CustomPainter {
  const _PasswordChangedPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final s = math.min(size.width / 1.12, size.height);
    final cx = size.width / 2;
    final cy = size.height / 2;

    // Circular soft backdrop
    canvas.drawCircle(
      Offset(cx, cy),
      s * 0.45,
      Paint()..color = _kBackdropCircle,
    );

    // Closed padlock shackle
    final shacklePaint = Paint()
      ..color = _kNavyOutline
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.038
      ..strokeCap = StrokeCap.round;

    final shackleRect = Rect.fromCenter(
      center: Offset(cx, cy - s * 0.17),
      width: s * 0.155,
      height: s * 0.19,
    );
    canvas.drawArc(shackleRect, math.pi, math.pi, false, shacklePaint);
    canvas.drawLine(
      Offset(cx - s * 0.0775, cy - s * 0.17),
      Offset(cx - s * 0.0775, cy - s * 0.10),
      shacklePaint,
    );
    canvas.drawLine(
      Offset(cx + s * 0.0775, cy - s * 0.17),
      Offset(cx + s * 0.0775, cy - s * 0.10),
      shacklePaint,
    );

    // Blue padlock body
    final lockRRect = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(cx, cy - s * 0.02),
        width: s * 0.285,
        height: s * 0.225,
      ),
      Radius.circular(s * 0.048),
    );
    canvas.drawRRect(lockRRect, Paint()..color = _kIllustrationBlue);

    // White keyhole
    canvas.drawCircle(
      Offset(cx, cy - s * 0.045),
      s * 0.032,
      Paint()..color = AppColors.surfaceWhite,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(cx, cy + s * 0.008),
          width: s * 0.026,
          height: s * 0.075,
        ),
        Radius.circular(s * 0.013),
      ),
      Paint()..color = AppColors.surfaceWhite,
    );

    // Two stacked password dot pills
    _drawPasswordDotsPill(
      canvas,
      center: Offset(cx, cy + s * 0.205),
      width: s * 0.56,
      height: s * 0.098,
      s: s,
    );
    _drawPasswordDotsPill(
      canvas,
      center: Offset(cx, cy + s * 0.34),
      width: s * 0.56,
      height: s * 0.098,
      s: s,
    );

    // Floating amber refresh/sync badge on top-right
    final badgeCenter = Offset(cx + s * 0.275, cy - s * 0.065);
    canvas.drawCircle(badgeCenter, s * 0.096, Paint()..color = _kAmberAccent);
    final arrowPaint = Paint()
      ..color = AppColors.surfaceWhite
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.021
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    final arcRect = Rect.fromCircle(center: badgeCenter, radius: s * 0.048);
    // Top arc + arrow head
    canvas.drawArc(arcRect, math.pi * 1.12, math.pi * 0.72, false, arrowPaint);
    final topTip = Offset(
      badgeCenter.dx + s * 0.048 * math.cos(math.pi * 1.84),
      badgeCenter.dy + s * 0.048 * math.sin(math.pi * 1.84),
    );
    canvas.drawPath(
      Path()
        ..moveTo(topTip.dx - s * 0.024, topTip.dy - s * 0.004)
        ..lineTo(topTip.dx, topTip.dy)
        ..lineTo(topTip.dx + s * 0.005, topTip.dy - s * 0.024),
      arrowPaint,
    );
    // Bottom arc + arrow head
    canvas.drawArc(arcRect, math.pi * 0.12, math.pi * 0.72, false, arrowPaint);
    final botTip = Offset(
      badgeCenter.dx + s * 0.048 * math.cos(math.pi * 0.84),
      badgeCenter.dy + s * 0.048 * math.sin(math.pi * 0.84),
    );
    canvas.drawPath(
      Path()
        ..moveTo(botTip.dx + s * 0.024, botTip.dy + s * 0.004)
        ..lineTo(botTip.dx, botTip.dy)
        ..lineTo(botTip.dx - s * 0.005, botTip.dy + s * 0.024),
      arrowPaint,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

void _drawPasswordDotsPill(
  Canvas canvas, {
  required Offset center,
  required double width,
  required double height,
  required double s,
}) {
  final pill = RRect.fromRectAndRadius(
    Rect.fromCenter(center: center, width: width, height: height),
    Radius.circular(height / 2),
  );
  canvas.drawRRect(pill, Paint()..color = AppColors.surfaceWhite);
  canvas.drawRRect(
    pill,
    Paint()
      ..color = _kIllustrationBlue
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.011,
  );
  const dotCount = 7;
  final spacing = (width - s * 0.12) / (dotCount - 1);
  final startX = center.dx - (spacing * (dotCount - 1)) / 2;
  final dotPaint = Paint()..color = _kIllustrationBlue;
  for (var i = 0; i < dotCount; i++) {
    canvas.drawCircle(
      Offset(startX + i * spacing, center.dy),
      s * 0.013,
      dotPaint,
    );
  }
}
